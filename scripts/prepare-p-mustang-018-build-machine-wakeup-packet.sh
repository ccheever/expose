#!/bin/bash
# Expose OS - prepare a P-MUSTANG 018 wake-up packet on build-machine.
# @ref LLP 0134#p-mustang - Porcelain wake-up prep can be remote/no-device, but phone work remains attended and claim-gated.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh [options]

Runs the no-device P-MUSTANG 018 wake-up packet on build-machine, then copies
the packet directory back to this host. This wrapper does not edit board rows,
create locks, run adb/fastboot, use say, or touch a phone.

Options:
  --build-host HOST              SSH host. Default: build-machine.
  --remote-repo DIR              Remote expose checkout.
                                  Default: /home/ccheever/projects/expose-p-mustang-main.
  --remote-build-root DIR        Remote EXPOSE_BUILD_ROOT.
                                  Default: /home/ccheever/expose-build.
  --remote-output-root DIR       Remote packet root.
  --local-output-root DIR        Local packet mirror root.
  --sync-remote                  Fetch and fast-forward the remote checkout
                                  before preparing the packet.
  --since UTC                    Claim-plan start timestamp.
  --expires UTC                  Claim-plan expiration timestamp.
  --minutes N                    Claim-plan duration when --expires is omitted.
                                  Default: 45.
  --holder TEXT                  Claim-plan holder. Default: Codex P-MUSTANG.
  --remote-status-checker CMD    Remote status checker command to pass through
                                  for fixture tests. Default:
                                  ./scripts/check-p-mustang-lane-status.sh.
  --remote-candidate-scan CMD    Remote retained-evidence scanner command to
                                  pass through for fixture tests. Default:
                                  ./scripts/scan-p-mustang-replication-candidates.sh.
  -h, --help                     Show this help.

Environment:
  P_MUSTANG_WAKEUP_PACKET_STAMP  Override packet timestamp for tests.
  P_MUSTANG_WRAPPER_SOURCE_REF   Override local wrapper source ref for tests.
  P_MUSTANG_PACKET_SSH_COMMAND   Override ssh command for tests.
  P_MUSTANG_PACKET_SCP_COMMAND   Override scp command for tests.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="${P_MUSTANG_WAKEUP_PACKET_STAMP:-$(date -u +%Y%m%dT%H%M%SZ)}"
BUILD_HOST="${BUILD_HOST:-build-machine}"
REMOTE_REPO=/home/ccheever/projects/expose-p-mustang-main
REMOTE_BUILD_ROOT=/home/ccheever/expose-build
REMOTE_OUTPUT_ROOT=/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets
LOCAL_OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets"
REMOTE_STATUS_CHECKER=./scripts/check-p-mustang-lane-status.sh
REMOTE_CANDIDATE_SCAN=./scripts/scan-p-mustang-replication-candidates.sh
SYNC_REMOTE=no
MINUTES=45
HOLDER="Codex P-MUSTANG"
SINCE=""
EXPIRES=""
D6_CHECKLIST_STATUS_KEYS="lane_identity expose_kernel_active expose_pid1 no_stock_init host_repeatable_boot built_in_display_text keyboard_shell_input rootfs_bundle_review rootfs_write_readback reboot_persistence power_cycle_persistence image_source_partition_recovery_doc non_operator_reproduction evidence_control_transition"
SSH_COMMAND="${P_MUSTANG_PACKET_SSH_COMMAND:-ssh}"
SCP_COMMAND="${P_MUSTANG_PACKET_SCP_COMMAND:-scp}"
FRESHNESS_CHECKER="$SCRIPT_DIR/check-p-mustang-018-wakeup-packet-current.sh"
WRAPPER_SOURCE_REF="${P_MUSTANG_WRAPPER_SOURCE_REF:-$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null | tr -d '\r' || true)}"
WRAPPER_SOURCE_REF_STATUS=local_git_head
if [ -n "${P_MUSTANG_WRAPPER_SOURCE_REF:-}" ]; then
    WRAPPER_SOURCE_REF_STATUS=env_override
elif [ -z "$WRAPPER_SOURCE_REF" ]; then
    WRAPPER_SOURCE_REF=missing
    WRAPPER_SOURCE_REF_STATUS=missing
fi

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

value_or_missing() {
    local key="$1"
    local file="$2"
    local value

    value="$(summary_value "$key" "$file")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
    else
        printf 'missing\n'
    fi
}

emit_remote_d6_checklist_fields() {
    local source_file="$1"
    local item

    echo "remote_d6_prompt_to_artifact_checklist_items=$(value_or_missing d6_prompt_to_artifact_checklist_items "$source_file")"
    for item in $D6_CHECKLIST_STATUS_KEYS; do
        echo "remote_d6_checklist_${item}_status=$(value_or_missing "d6_checklist_${item}_status" "$source_file")"
    done
}

remote_quote() {
    printf '%q' "$1"
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --build-host)
            [ "$#" -ge 2 ] || { echo "ERROR: --build-host requires a value." >&2; exit 2; }
            BUILD_HOST="$2"
            shift 2
            ;;
        --remote-repo)
            [ "$#" -ge 2 ] || { echo "ERROR: --remote-repo requires a value." >&2; exit 2; }
            REMOTE_REPO="$2"
            shift 2
            ;;
        --remote-build-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --remote-build-root requires a value." >&2; exit 2; }
            REMOTE_BUILD_ROOT="$2"
            shift 2
            ;;
        --remote-output-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --remote-output-root requires a value." >&2; exit 2; }
            REMOTE_OUTPUT_ROOT="$2"
            shift 2
            ;;
        --local-output-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --local-output-root requires a value." >&2; exit 2; }
            LOCAL_OUTPUT_ROOT="$2"
            shift 2
            ;;
        --sync-remote)
            SYNC_REMOTE=yes
            shift
            ;;
        --since)
            [ "$#" -ge 2 ] || { echo "ERROR: --since requires a value." >&2; exit 2; }
            SINCE="$2"
            shift 2
            ;;
        --expires)
            [ "$#" -ge 2 ] || { echo "ERROR: --expires requires a value." >&2; exit 2; }
            EXPIRES="$2"
            shift 2
            ;;
        --minutes)
            [ "$#" -ge 2 ] || { echo "ERROR: --minutes requires a value." >&2; exit 2; }
            MINUTES="$2"
            shift 2
            ;;
        --holder)
            [ "$#" -ge 2 ] || { echo "ERROR: --holder requires a value." >&2; exit 2; }
            HOLDER="$2"
            shift 2
            ;;
        --remote-status-checker)
            [ "$#" -ge 2 ] || { echo "ERROR: --remote-status-checker requires a value." >&2; exit 2; }
            REMOTE_STATUS_CHECKER="$2"
            shift 2
            ;;
        --remote-candidate-scan)
            [ "$#" -ge 2 ] || { echo "ERROR: --remote-candidate-scan requires a value." >&2; exit 2; }
            REMOTE_CANDIDATE_SCAN="$2"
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

REMOTE_RUN_DIR="$REMOTE_OUTPUT_ROOT/$STAMP"
LOCAL_RUN_DIR="$LOCAL_OUTPUT_ROOT/$STAMP"
TMP_LOG_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-build-machine-wakeup.XXXXXX")"
REMOTE_STDOUT_TMP="$TMP_LOG_ROOT/remote-stdout.txt"
REMOTE_STDERR_TMP="$TMP_LOG_ROOT/remote-stderr.txt"
SCP_STDERR_TMP="$TMP_LOG_ROOT/scp-stderr.txt"
FRESHNESS_STDOUT_TMP="$TMP_LOG_ROOT/freshness-stdout.txt"
FRESHNESS_STDERR_TMP="$TMP_LOG_ROOT/freshness-stderr.txt"
trap 'rm -rf "$TMP_LOG_ROOT"' EXIT

remote_cmd="cd $(remote_quote "$REMOTE_REPO") && "
if [ "$SYNC_REMOTE" = yes ]; then
    remote_cmd+="git fetch --quiet origin main && git merge --ff-only origin/main && "
fi
remote_cmd+="P_MUSTANG_WAKEUP_PACKET_STAMP=$(remote_quote "$STAMP") EXPOSE_BUILD_ROOT=$(remote_quote "$REMOTE_BUILD_ROOT") ./scripts/prepare-p-mustang-018-wakeup-packet.sh --output-root $(remote_quote "$REMOTE_OUTPUT_ROOT") --minutes $(remote_quote "$MINUTES") --holder $(remote_quote "$HOLDER") --status-checker $(remote_quote "$REMOTE_STATUS_CHECKER") --candidate-scan $(remote_quote "$REMOTE_CANDIDATE_SCAN")"
[ -z "$SINCE" ] || remote_cmd+=" --since $(remote_quote "$SINCE")"
[ -z "$EXPIRES" ] || remote_cmd+=" --expires $(remote_quote "$EXPIRES")"

remote_rc=0
set +e
"$SSH_COMMAND" "$BUILD_HOST" "$remote_cmd" >"$REMOTE_STDOUT_TMP" 2>"$REMOTE_STDERR_TMP"
remote_rc=$?
set -e

mkdir -p "$LOCAL_OUTPUT_ROOT"
download_rc=0
if [ "$remote_rc" -eq 0 ] || [ "$remote_rc" -eq 3 ]; then
    rm -rf "$LOCAL_RUN_DIR"
    set +e
    "$SCP_COMMAND" -r "$BUILD_HOST:$REMOTE_RUN_DIR" "$LOCAL_OUTPUT_ROOT/" 2>"$SCP_STDERR_TMP"
    download_rc=$?
    set -e
fi

if [ "$download_rc" -ne 0 ] || [ ! -d "$LOCAL_RUN_DIR" ]; then
    mkdir -p "$LOCAL_RUN_DIR"
fi

cp "$REMOTE_STDOUT_TMP" "$LOCAL_RUN_DIR/remote-stdout.txt"
cp "$REMOTE_STDERR_TMP" "$LOCAL_RUN_DIR/remote-stderr.txt"
[ ! -f "$SCP_STDERR_TMP" ] || cp "$SCP_STDERR_TMP" "$LOCAL_RUN_DIR/scp-stderr.txt"
ln -sfn "$STAMP" "$LOCAL_OUTPUT_ROOT/latest"

REMOTE_PACKET_SUMMARY="$LOCAL_RUN_DIR/summary.txt"
LOCAL_WRAPPER_SUMMARY="$LOCAL_RUN_DIR/local-wrapper-summary.txt"
LOCAL_D6_AUDIT_LOG="$LOCAL_RUN_DIR/d6-audit.txt"
LOCAL_D6_AUDIT_GAP_FILE="$LOCAL_RUN_DIR/d6-audit-gaps.txt"
LOCAL_D6_AUDIT_GAP_SUMMARY_FILE="$LOCAL_RUN_DIR/d6-audit-gap-summary.txt"
LOCAL_CANDIDATE_SCAN_FILE="$LOCAL_RUN_DIR/retained-candidate-scan.txt"
remote_packet_result="missing"
remote_lane_status="missing"
remote_attended_preflight_status="missing"
remote_attended_preflight_gap_count="missing"
remote_attended_preflight_gaps="missing"
remote_attended_preflight_effective_authority="missing"
remote_attended_preflight_effective_status="missing"
remote_attended_preflight_effective_gap_count="missing"
remote_attended_preflight_effective_gaps="missing"
remote_d6_result="missing"
remote_d6_rootfs_bundle="missing"
remote_d6_rootfs_expected_source_ref="missing"
remote_d6_rootfs_expected_doc_path="missing"
remote_d6_source_ref="missing"
remote_d6_source_ref_status="missing"
remote_d6_pass_count="missing"
remote_d6_gaps="missing"
remote_d6_gap_keys="missing"
remote_d6_audit_minimum_next_step="missing"
remote_d6_objective="missing"
remote_d6_required_deliverables="missing"
remote_d6_required_evidence_paths="missing"
remote_d6_completion_missing_requirements="missing"
remote_d6_completion_audit_status="missing"
remote_d6_log="missing"
remote_d6_gap_summary_result="missing"
remote_d6_gap_minimum_next_step="missing"
remote_candidate_scan_result="missing"
remote_candidate_scan_scanned="missing"
remote_candidate_scan_ready="missing"
remote_candidate_scan_malformed="missing"
remote_candidate_scan_file="missing"
remote_other_lane_claim_holders="missing"
remote_board_claim_blocker_expiries="missing"
remote_lock_blocker_expiries="missing"
remote_board_claim_blocker_expired_resources="missing"
remote_board_claim_blocker_missing_expiry_resources="missing"
remote_lock_blocker_expired_resources="missing"
remote_lock_blocker_missing_expiry_resources="missing"
remote_blocking_claims_release_after_utc="missing"
remote_blocker_reason="missing"
remote_safe_unattended_action="missing"
remote_green_lane_status="missing"
remote_green_next_operator_action="missing"
remote_green_supervisor_final_result="missing"
remote_green_supervisor_action_result="missing"
remote_green_supervisor_progress_stale="missing"
remote_green_018_summary="missing"
remote_green_018_summary_source="missing"
remote_green_018_latest_summary="missing"
remote_green_018_latest_result="missing"
remote_green_018_latest_gate_gap_count="missing"
remote_green_018_latest_age_seconds="missing"
remote_green_018_latest_stale="missing"
remote_green_018_latest_stale_threshold_seconds="missing"
remote_green_018_latest_review_present="missing"
remote_green_018_latest_probe_init_boot_expected_sha256="missing"
remote_green_018_latest_probe_init_boot_actual_sha256="missing"
remote_green_018_latest_artifact_sha256s_expected_sha256="missing"
remote_green_018_latest_artifact_sha256s_actual_sha256="missing"
remote_green_018_review_current="missing"
remote_green_018_review_freshness_result="missing"
remote_green_018_review_result="missing"
remote_green_018_review_verdict="missing"
remote_green_018_review_gap_count="missing"
remote_green_018_review_next_result="missing"
remote_green_018_review_next_candidate="missing"
remote_green_018_review_phone_run_authorized="missing"
remote_green_018_review_waiting_supplier_active="missing"
remote_green_018_review_role_switch_waiting_supplier_values="missing"
remote_green_018_review_role_switch_waiting_supplier_active="missing"
remote_green_018_review_role_switch_device_links="missing"
remote_green_018_review_deferred_probe_listed="missing"
remote_green_018_review_discriminator_summary="missing"
remote_green_018_review_deferred_probe_detail="missing"
remote_green_018_review_deferred_probe_chain_hint="missing"
remote_green_018_review_deferred_probe_chain_hint_status="missing"
remote_green_018_review_waiting_supplier_paths_detail="missing"
remote_green_018_review_waiting_supplier_active_detail="missing"
remote_green_018_review_role_switch_waiting_supplier_detail="missing"
remote_green_018_review_role_switch_device_link_detail="missing"
remote_green_018_review_device_link_detail="missing"
remote_green_018_review_dp_altmode_detail="missing"
remote_green_018_review_effective_authority="missing"
remote_green_018_review_effective_freshness_result="missing"
remote_green_018_review_effective_next_result="missing"
remote_green_018_review_effective_next_candidate="missing"
remote_green_018_review_effective_phone_run_authorized="missing"
remote_green_018_review_effective_waiting_supplier_active="missing"
remote_green_018_review_effective_role_switch_waiting_supplier_values="missing"
remote_green_018_review_effective_role_switch_waiting_supplier_active="missing"
remote_green_018_review_effective_role_switch_device_links="missing"
remote_green_018_review_effective_deferred_probe_listed="missing"
remote_green_018_review_effective_discriminator_summary="missing"
remote_green_018_review_effective_deferred_probe_detail="missing"
remote_green_018_review_effective_deferred_probe_chain_hint="missing"
remote_green_018_review_effective_deferred_probe_chain_hint_status="missing"
remote_green_018_review_effective_waiting_supplier_paths_detail="missing"
remote_green_018_review_effective_waiting_supplier_active_detail="missing"
remote_green_018_review_effective_role_switch_waiting_supplier_detail="missing"
remote_green_018_review_effective_role_switch_device_link_detail="missing"
remote_green_018_review_effective_device_link_detail="missing"
remote_green_018_review_effective_dp_altmode_detail="missing"
remote_review_packet_role_switch_waiting_supplier_values="missing"
remote_review_packet_role_switch_waiting_supplier_active="missing"
remote_review_packet_role_switch_device_links="missing"
remote_review_packet_deferred_probe_detail="missing"
remote_review_packet_deferred_probe_chain_hint="missing"
remote_review_packet_deferred_probe_chain_hint_status="missing"
remote_review_packet_waiting_supplier_paths_detail="missing"
remote_review_packet_waiting_supplier_active_detail="missing"
remote_review_packet_role_switch_waiting_supplier_detail="missing"
remote_review_packet_role_switch_device_link_detail="missing"
remote_review_packet_device_link_detail="missing"
remote_review_packet_dp_altmode_detail="missing"
remote_source_ref="missing"
remote_wakeup_packet_command="missing"
remote_build_machine_wakeup_packet_command="missing"
remote_claim_plan_since_utc="missing"
remote_claim_plan_expires_utc="missing"
remote_claim_plan_now_utc="missing"
remote_claim_plan_expiry_status="missing"
remote_claim_plan_evidence="missing"
remote_claim_plan_evidence_status="missing"
if [ -f "$REMOTE_PACKET_SUMMARY" ]; then
    remote_packet_result="$(value_or_missing packet_result "$REMOTE_PACKET_SUMMARY")"
    remote_lane_status="$(value_or_missing lane_status "$REMOTE_PACKET_SUMMARY")"
    remote_attended_preflight_status="$(value_or_missing mustang_018_attended_preflight_status "$REMOTE_PACKET_SUMMARY")"
    remote_attended_preflight_gap_count="$(value_or_missing mustang_018_attended_preflight_gap_count "$REMOTE_PACKET_SUMMARY")"
    remote_attended_preflight_gaps="$(value_or_missing mustang_018_attended_preflight_gaps "$REMOTE_PACKET_SUMMARY")"
    remote_attended_preflight_effective_authority="$(value_or_missing attended_preflight_effective_authority "$REMOTE_PACKET_SUMMARY")"
    remote_attended_preflight_effective_status="$(value_or_missing attended_preflight_effective_status "$REMOTE_PACKET_SUMMARY")"
    remote_attended_preflight_effective_gap_count="$(value_or_missing attended_preflight_effective_gap_count "$REMOTE_PACKET_SUMMARY")"
    remote_attended_preflight_effective_gaps="$(value_or_missing attended_preflight_effective_gaps "$REMOTE_PACKET_SUMMARY")"
    remote_d6_result="$(value_or_missing d6_audit_result "$REMOTE_PACKET_SUMMARY")"
    remote_d6_rootfs_bundle="$(value_or_missing d6_rootfs_bundle "$REMOTE_PACKET_SUMMARY")"
    remote_d6_rootfs_expected_source_ref="$(value_or_missing d6_rootfs_expected_source_ref "$REMOTE_PACKET_SUMMARY")"
    remote_d6_rootfs_expected_doc_path="$(value_or_missing d6_rootfs_expected_doc_path "$REMOTE_PACKET_SUMMARY")"
    remote_d6_source_ref="$(value_or_missing d6_audit_source_ref "$REMOTE_PACKET_SUMMARY")"
    remote_d6_source_ref_status="$(value_or_missing d6_audit_source_ref_status "$REMOTE_PACKET_SUMMARY")"
    remote_d6_pass_count="$(value_or_missing d6_audit_pass_count "$REMOTE_PACKET_SUMMARY")"
    remote_d6_gaps="$(value_or_missing d6_audit_gap_count "$REMOTE_PACKET_SUMMARY")"
    remote_d6_gap_keys="$(value_or_missing d6_audit_gap_keys "$REMOTE_PACKET_SUMMARY")"
    remote_d6_audit_minimum_next_step="$(value_or_missing d6_audit_minimum_next_step "$REMOTE_PACKET_SUMMARY")"
    remote_d6_objective="$(value_or_missing d6_objective "$REMOTE_PACKET_SUMMARY")"
    remote_d6_required_deliverables="$(value_or_missing d6_required_deliverables "$REMOTE_PACKET_SUMMARY")"
    remote_d6_required_evidence_paths="$(value_or_missing d6_required_evidence_paths "$REMOTE_PACKET_SUMMARY")"
    remote_d6_completion_missing_requirements="$(value_or_missing d6_completion_missing_requirements "$REMOTE_PACKET_SUMMARY")"
    remote_d6_completion_audit_status="$(value_or_missing d6_completion_audit_status "$REMOTE_PACKET_SUMMARY")"
    remote_d6_log="$(value_or_missing d6_audit_log "$REMOTE_PACKET_SUMMARY")"
    remote_d6_gap_summary_result="$(value_or_missing d6_gap_summary_result "$REMOTE_PACKET_SUMMARY")"
    remote_d6_gap_minimum_next_step="$(value_or_missing d6_gap_minimum_next_step "$REMOTE_PACKET_SUMMARY")"
    remote_candidate_scan_result="$(value_or_missing candidate_scan_result "$REMOTE_PACKET_SUMMARY")"
    remote_candidate_scan_scanned="$(value_or_missing candidate_scan_scanned "$REMOTE_PACKET_SUMMARY")"
    remote_candidate_scan_ready="$(value_or_missing candidate_scan_ready "$REMOTE_PACKET_SUMMARY")"
    remote_candidate_scan_malformed="$(value_or_missing candidate_scan_malformed "$REMOTE_PACKET_SUMMARY")"
    remote_candidate_scan_file="$(value_or_missing candidate_scan_file "$REMOTE_PACKET_SUMMARY")"
    remote_other_lane_claim_holders="$(value_or_missing other_lane_claim_holders "$REMOTE_PACKET_SUMMARY")"
    remote_board_claim_blocker_expiries="$(value_or_missing board_claim_blocker_expiries "$REMOTE_PACKET_SUMMARY")"
    remote_lock_blocker_expiries="$(value_or_missing lock_blocker_expiries "$REMOTE_PACKET_SUMMARY")"
    remote_board_claim_blocker_expired_resources="$(value_or_missing board_claim_blocker_expired_resources "$REMOTE_PACKET_SUMMARY")"
    remote_board_claim_blocker_missing_expiry_resources="$(value_or_missing board_claim_blocker_missing_expiry_resources "$REMOTE_PACKET_SUMMARY")"
    remote_lock_blocker_expired_resources="$(value_or_missing lock_blocker_expired_resources "$REMOTE_PACKET_SUMMARY")"
    remote_lock_blocker_missing_expiry_resources="$(value_or_missing lock_blocker_missing_expiry_resources "$REMOTE_PACKET_SUMMARY")"
    remote_blocking_claims_release_after_utc="$(value_or_missing blocking_claims_release_after_utc "$REMOTE_PACKET_SUMMARY")"
    remote_blocker_reason="$(value_or_missing blocker_reason "$REMOTE_PACKET_SUMMARY")"
    remote_safe_unattended_action="$(value_or_missing safe_unattended_action "$REMOTE_PACKET_SUMMARY")"
    remote_green_lane_status="$(value_or_missing green_lane_status "$REMOTE_PACKET_SUMMARY")"
    remote_green_next_operator_action="$(value_or_missing green_next_operator_action "$REMOTE_PACKET_SUMMARY")"
    remote_green_supervisor_final_result="$(value_or_missing green_supervisor_final_result "$REMOTE_PACKET_SUMMARY")"
    remote_green_supervisor_action_result="$(value_or_missing green_supervisor_action_result "$REMOTE_PACKET_SUMMARY")"
    remote_green_supervisor_progress_stale="$(value_or_missing green_supervisor_progress_stale "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_summary="$(value_or_missing green_module_bind_audit_018_summary "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_summary_source="$(value_or_missing green_module_bind_audit_018_summary_source "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_summary="$(value_or_missing green_module_bind_audit_018_latest_summary "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_result="$(value_or_missing green_module_bind_audit_018_latest_result "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_gate_gap_count="$(value_or_missing green_module_bind_audit_018_latest_gate_gap_count "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_age_seconds="$(value_or_missing green_module_bind_audit_018_latest_age_seconds "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_stale="$(value_or_missing green_module_bind_audit_018_latest_stale "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_stale_threshold_seconds="$(value_or_missing green_module_bind_audit_018_latest_stale_threshold_seconds "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_review_present="$(value_or_missing green_module_bind_audit_018_latest_review_present "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_probe_init_boot_expected_sha256="$(value_or_missing green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_probe_init_boot_actual_sha256="$(value_or_missing green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_artifact_sha256s_expected_sha256="$(value_or_missing green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_latest_artifact_sha256s_actual_sha256="$(value_or_missing green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_current="$(value_or_missing green_module_bind_audit_018_review_current "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_freshness_result="$(value_or_missing green_module_bind_audit_018_review_freshness_result "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_result="$(value_or_missing green_module_bind_audit_018_review_result "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_verdict="$(value_or_missing green_module_bind_audit_018_review_verdict "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_gap_count="$(value_or_missing green_module_bind_audit_018_review_gap_count "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_next_result="$(value_or_missing green_module_bind_audit_018_review_next_result "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_next_candidate="$(value_or_missing green_module_bind_audit_018_review_next_candidate "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_phone_run_authorized="$(value_or_missing green_module_bind_audit_018_review_phone_run_authorized "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_waiting_supplier_active="$(value_or_missing green_module_bind_audit_018_review_waiting_supplier_active "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_role_switch_waiting_supplier_values="$(value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_role_switch_waiting_supplier_active="$(value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_role_switch_device_links="$(value_or_missing green_module_bind_audit_018_review_role_switch_device_links "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_deferred_probe_listed="$(value_or_missing green_module_bind_audit_018_review_deferred_probe_listed "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_discriminator_summary="$(value_or_missing green_module_bind_audit_018_review_discriminator_summary "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_deferred_probe_detail="$(value_or_missing green_module_bind_audit_018_review_deferred_probe_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_deferred_probe_chain_hint="$(value_or_missing green_module_bind_audit_018_review_deferred_probe_chain_hint "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_deferred_probe_chain_hint_status="$(value_or_missing green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_waiting_supplier_paths_detail="$(value_or_missing green_module_bind_audit_018_review_waiting_supplier_paths_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_waiting_supplier_active_detail="$(value_or_missing green_module_bind_audit_018_review_waiting_supplier_active_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_role_switch_waiting_supplier_detail="$(value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_role_switch_device_link_detail="$(value_or_missing green_module_bind_audit_018_review_role_switch_device_link_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_device_link_detail="$(value_or_missing green_module_bind_audit_018_review_device_link_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_dp_altmode_detail="$(value_or_missing green_module_bind_audit_018_review_dp_altmode_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_authority="$(value_or_missing green_module_bind_audit_018_review_effective_authority "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_freshness_result="$(value_or_missing green_module_bind_audit_018_review_effective_freshness_result "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_next_result="$(value_or_missing green_module_bind_audit_018_review_effective_next_result "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_next_candidate="$(value_or_missing green_module_bind_audit_018_review_effective_next_candidate "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_phone_run_authorized="$(value_or_missing green_module_bind_audit_018_review_effective_phone_run_authorized "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_waiting_supplier_active="$(value_or_missing green_module_bind_audit_018_review_effective_waiting_supplier_active "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_role_switch_waiting_supplier_values="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_role_switch_waiting_supplier_active="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_role_switch_device_links="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_device_links "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_deferred_probe_listed="$(value_or_missing green_module_bind_audit_018_review_effective_deferred_probe_listed "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_discriminator_summary="$(value_or_missing green_module_bind_audit_018_review_effective_discriminator_summary "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_deferred_probe_detail="$(value_or_missing green_module_bind_audit_018_review_effective_deferred_probe_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_deferred_probe_chain_hint="$(value_or_missing green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_deferred_probe_chain_hint_status="$(value_or_missing green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_waiting_supplier_paths_detail="$(value_or_missing green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_waiting_supplier_active_detail="$(value_or_missing green_module_bind_audit_018_review_effective_waiting_supplier_active_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_role_switch_waiting_supplier_detail="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_role_switch_device_link_detail="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_device_link_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_device_link_detail="$(value_or_missing green_module_bind_audit_018_review_effective_device_link_detail "$REMOTE_PACKET_SUMMARY")"
    remote_green_018_review_effective_dp_altmode_detail="$(value_or_missing green_module_bind_audit_018_review_effective_dp_altmode_detail "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_role_switch_waiting_supplier_values="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_values "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_role_switch_waiting_supplier_active="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_active "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_role_switch_device_links="$(value_or_missing mustang_018_review_packet_role_switch_device_links "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_deferred_probe_detail="$(value_or_missing mustang_018_review_packet_deferred_probe_detail "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_deferred_probe_chain_hint="$(value_or_missing mustang_018_review_packet_deferred_probe_chain_hint "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_deferred_probe_chain_hint_status="$(value_or_missing mustang_018_review_packet_deferred_probe_chain_hint_status "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_waiting_supplier_paths_detail="$(value_or_missing mustang_018_review_packet_waiting_supplier_paths_detail "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_waiting_supplier_active_detail="$(value_or_missing mustang_018_review_packet_waiting_supplier_active_detail "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_role_switch_waiting_supplier_detail="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_detail "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_role_switch_device_link_detail="$(value_or_missing mustang_018_review_packet_role_switch_device_link_detail "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_device_link_detail="$(value_or_missing mustang_018_review_packet_device_link_detail "$REMOTE_PACKET_SUMMARY")"
    remote_review_packet_dp_altmode_detail="$(value_or_missing mustang_018_review_packet_dp_altmode_detail "$REMOTE_PACKET_SUMMARY")"
    remote_source_ref="$(value_or_missing mustang_018_source_ref "$REMOTE_PACKET_SUMMARY")"
    remote_wakeup_packet_command="$(value_or_missing mustang_018_wakeup_packet_command "$REMOTE_PACKET_SUMMARY")"
    remote_build_machine_wakeup_packet_command="$(value_or_missing mustang_018_build_machine_wakeup_packet_command "$REMOTE_PACKET_SUMMARY")"
    remote_claim_plan_since_utc="$(value_or_missing claim_plan_since_utc "$REMOTE_PACKET_SUMMARY")"
    remote_claim_plan_expires_utc="$(value_or_missing claim_plan_expires_utc "$REMOTE_PACKET_SUMMARY")"
    remote_claim_plan_now_utc="$(value_or_missing claim_plan_now_utc "$REMOTE_PACKET_SUMMARY")"
    remote_claim_plan_expiry_status="$(value_or_missing claim_plan_expiry_status "$REMOTE_PACKET_SUMMARY")"
    remote_claim_plan_evidence="$(value_or_missing claim_plan_evidence "$REMOTE_PACKET_SUMMARY")"
    remote_claim_plan_evidence_status="$(value_or_missing claim_plan_evidence_status "$REMOTE_PACKET_SUMMARY")"
fi

if [ "$remote_d6_log" != missing ]; then
    case "$remote_d6_log" in
        "$REMOTE_RUN_DIR"/*)
            local_d6_candidate="$LOCAL_RUN_DIR/${remote_d6_log#"$REMOTE_RUN_DIR"/}"
            if [ -f "$local_d6_candidate" ]; then
                LOCAL_D6_AUDIT_LOG="$local_d6_candidate"
            fi
            ;;
    esac
fi

if [ ! -f "$LOCAL_D6_AUDIT_LOG" ]; then
    while IFS= read -r local_d6_candidate; do
        LOCAL_D6_AUDIT_LOG="$local_d6_candidate"
        break
    done < <(find "$LOCAL_RUN_DIR" -maxdepth 1 -type f -name '*-d6-audit.txt' -print 2>/dev/null | sort)
fi

if [ "$remote_candidate_scan_file" != missing ]; then
    case "$remote_candidate_scan_file" in
        "$REMOTE_RUN_DIR"/*)
            local_candidate_scan_candidate="$LOCAL_RUN_DIR/${remote_candidate_scan_file#"$REMOTE_RUN_DIR"/}"
            if [ -f "$local_candidate_scan_candidate" ]; then
                LOCAL_CANDIDATE_SCAN_FILE="$local_candidate_scan_candidate"
            fi
            ;;
    esac
fi

if [ ! -f "$LOCAL_CANDIDATE_SCAN_FILE" ]; then
    while IFS= read -r local_candidate_scan_candidate; do
        LOCAL_CANDIDATE_SCAN_FILE="$local_candidate_scan_candidate"
        break
    done < <(find "$LOCAL_RUN_DIR" -maxdepth 1 -type f -name '*-candidate-scan.txt' -print 2>/dev/null | sort)
fi

if [ "$remote_rc" -eq 0 ]; then
    wrapper_result=REMOTE_PACKET_READY
elif [ "$remote_rc" -eq 3 ]; then
    wrapper_result=REMOTE_PACKET_BLOCKED
else
    wrapper_result=ERROR_REMOTE_PACKET
fi

{
    echo "wrapper_result=$wrapper_result"
    echo "phone_run_authorized=no"
    echo "touches_phone=no"
    echo "mutates_board=no"
    echo "mutates_locks=no"
    echo "timestamp_utc=$STAMP"
    echo "wrapper_repo_root=$REPO_ROOT"
    echo "wrapper_source_ref=$WRAPPER_SOURCE_REF"
    echo "wrapper_source_ref_status=$WRAPPER_SOURCE_REF_STATUS"
    echo "build_host=$BUILD_HOST"
    echo "sync_remote=$SYNC_REMOTE"
    echo "remote_repo=$REMOTE_REPO"
    echo "remote_build_root=$REMOTE_BUILD_ROOT"
    echo "remote_output_root=$REMOTE_OUTPUT_ROOT"
    echo "remote_run_dir=$REMOTE_RUN_DIR"
    echo "remote_command=$remote_cmd"
    echo "remote_exit_code=$remote_rc"
    echo "download_exit_code=$download_rc"
    echo "local_output_root=$LOCAL_OUTPUT_ROOT"
    echo "local_run_dir=$LOCAL_RUN_DIR"
    echo "local_packet_summary=$REMOTE_PACKET_SUMMARY"
    echo "local_wrapper_summary=$LOCAL_WRAPPER_SUMMARY"
    echo "local_freshness_check_command=./scripts/check-p-mustang-018-wakeup-packet-current.sh --summary $LOCAL_WRAPPER_SUMMARY"
    if [ -f "$LOCAL_D6_AUDIT_LOG" ]; then
        echo "local_d6_audit_log=$LOCAL_D6_AUDIT_LOG"
    else
        echo "local_d6_audit_log=missing"
    fi
    if [ -f "$LOCAL_D6_AUDIT_GAP_FILE" ]; then
        echo "local_d6_audit_gap_file=$LOCAL_D6_AUDIT_GAP_FILE"
    else
        echo "local_d6_audit_gap_file=missing"
    fi
    if [ -f "$LOCAL_D6_AUDIT_GAP_SUMMARY_FILE" ]; then
        echo "local_d6_audit_gap_summary_file=$LOCAL_D6_AUDIT_GAP_SUMMARY_FILE"
    else
        echo "local_d6_audit_gap_summary_file=missing"
    fi
    if [ -f "$LOCAL_CANDIDATE_SCAN_FILE" ]; then
        echo "local_candidate_scan_file=$LOCAL_CANDIDATE_SCAN_FILE"
    else
        echo "local_candidate_scan_file=missing"
    fi
    echo "remote_packet_result=$remote_packet_result"
    echo "remote_lane_status=$remote_lane_status"
    echo "remote_mustang_018_source_ref=$remote_source_ref"
    echo "remote_mustang_018_wakeup_packet_command=$remote_wakeup_packet_command"
    echo "remote_mustang_018_build_machine_wakeup_packet_command=$remote_build_machine_wakeup_packet_command"
    echo "remote_claim_plan_since_utc=$remote_claim_plan_since_utc"
    echo "remote_claim_plan_expires_utc=$remote_claim_plan_expires_utc"
    echo "remote_claim_plan_now_utc=$remote_claim_plan_now_utc"
    echo "remote_claim_plan_expiry_status=$remote_claim_plan_expiry_status"
    echo "remote_claim_plan_evidence=$remote_claim_plan_evidence"
    echo "remote_claim_plan_evidence_status=$remote_claim_plan_evidence_status"
    echo "remote_mustang_018_attended_preflight_status=$remote_attended_preflight_status"
    echo "remote_mustang_018_attended_preflight_gap_count=$remote_attended_preflight_gap_count"
    echo "remote_mustang_018_attended_preflight_gaps=$remote_attended_preflight_gaps"
    echo "remote_mustang_018_attended_preflight_effective_authority=$remote_attended_preflight_effective_authority"
    echo "remote_mustang_018_attended_preflight_effective_status=$remote_attended_preflight_effective_status"
    echo "remote_mustang_018_attended_preflight_effective_gap_count=$remote_attended_preflight_effective_gap_count"
    echo "remote_mustang_018_attended_preflight_effective_gaps=$remote_attended_preflight_effective_gaps"
    echo "remote_d6_audit_result=$remote_d6_result"
    echo "remote_d6_rootfs_bundle=$remote_d6_rootfs_bundle"
    echo "remote_d6_rootfs_expected_source_ref=$remote_d6_rootfs_expected_source_ref"
    echo "remote_d6_rootfs_expected_doc_path=$remote_d6_rootfs_expected_doc_path"
    echo "remote_d6_audit_source_ref=$remote_d6_source_ref"
    echo "remote_d6_audit_source_ref_status=$remote_d6_source_ref_status"
    echo "remote_d6_audit_pass_count=$remote_d6_pass_count"
    echo "remote_d6_audit_gap_count=$remote_d6_gaps"
    echo "remote_d6_audit_gap_keys=$remote_d6_gap_keys"
    echo "remote_d6_audit_minimum_next_step=$remote_d6_audit_minimum_next_step"
    echo "remote_d6_objective=$remote_d6_objective"
    echo "remote_d6_required_deliverables=$remote_d6_required_deliverables"
    echo "remote_d6_required_evidence_paths=$remote_d6_required_evidence_paths"
    echo "remote_d6_completion_missing_requirements=$remote_d6_completion_missing_requirements"
    echo "remote_d6_completion_audit_status=$remote_d6_completion_audit_status"
    echo "remote_d6_audit_log=$remote_d6_log"
    echo "remote_d6_gap_summary_result=$remote_d6_gap_summary_result"
    echo "remote_d6_gap_minimum_next_step=$remote_d6_gap_minimum_next_step"
    emit_remote_d6_checklist_fields "$REMOTE_PACKET_SUMMARY"
    echo "remote_candidate_scan_result=$remote_candidate_scan_result"
    echo "remote_candidate_scan_scanned=$remote_candidate_scan_scanned"
    echo "remote_candidate_scan_ready=$remote_candidate_scan_ready"
    echo "remote_candidate_scan_malformed=$remote_candidate_scan_malformed"
    echo "remote_candidate_scan_file=$remote_candidate_scan_file"
    echo "remote_other_lane_claim_holders=$remote_other_lane_claim_holders"
    echo "remote_board_claim_blocker_expiries=$remote_board_claim_blocker_expiries"
    echo "remote_lock_blocker_expiries=$remote_lock_blocker_expiries"
    echo "remote_board_claim_blocker_expired_resources=$remote_board_claim_blocker_expired_resources"
    echo "remote_board_claim_blocker_missing_expiry_resources=$remote_board_claim_blocker_missing_expiry_resources"
    echo "remote_lock_blocker_expired_resources=$remote_lock_blocker_expired_resources"
    echo "remote_lock_blocker_missing_expiry_resources=$remote_lock_blocker_missing_expiry_resources"
    echo "remote_blocking_claims_release_after_utc=$remote_blocking_claims_release_after_utc"
    echo "remote_blocker_reason=$remote_blocker_reason"
    echo "remote_safe_unattended_action=$remote_safe_unattended_action"
    echo "remote_green_lane_status=$remote_green_lane_status"
    echo "remote_green_next_operator_action=$remote_green_next_operator_action"
    echo "remote_green_supervisor_final_result=$remote_green_supervisor_final_result"
    echo "remote_green_supervisor_action_result=$remote_green_supervisor_action_result"
    echo "remote_green_supervisor_progress_stale=$remote_green_supervisor_progress_stale"
    echo "remote_green_module_bind_audit_018_summary=$remote_green_018_summary"
    echo "remote_green_module_bind_audit_018_summary_source=$remote_green_018_summary_source"
    echo "remote_green_module_bind_audit_018_latest_summary=$remote_green_018_latest_summary"
    echo "remote_green_module_bind_audit_018_latest_result=$remote_green_018_latest_result"
    echo "remote_green_module_bind_audit_018_latest_gate_gap_count=$remote_green_018_latest_gate_gap_count"
    echo "remote_green_module_bind_audit_018_latest_age_seconds=$remote_green_018_latest_age_seconds"
    echo "remote_green_module_bind_audit_018_latest_stale=$remote_green_018_latest_stale"
    echo "remote_green_module_bind_audit_018_latest_stale_threshold_seconds=$remote_green_018_latest_stale_threshold_seconds"
    echo "remote_green_module_bind_audit_018_latest_review_present=$remote_green_018_latest_review_present"
    echo "remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=$remote_green_018_latest_probe_init_boot_expected_sha256"
    echo "remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256=$remote_green_018_latest_probe_init_boot_actual_sha256"
    echo "remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=$remote_green_018_latest_artifact_sha256s_expected_sha256"
    echo "remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256=$remote_green_018_latest_artifact_sha256s_actual_sha256"
    echo "remote_green_module_bind_audit_018_review_current=$remote_green_018_review_current"
    echo "remote_green_module_bind_audit_018_review_freshness_result=$remote_green_018_review_freshness_result"
    echo "remote_green_module_bind_audit_018_review_result=$remote_green_018_review_result"
    echo "remote_green_module_bind_audit_018_review_verdict=$remote_green_018_review_verdict"
    echo "remote_green_module_bind_audit_018_review_gap_count=$remote_green_018_review_gap_count"
    echo "remote_green_module_bind_audit_018_review_next_result=$remote_green_018_review_next_result"
    echo "remote_green_module_bind_audit_018_review_next_candidate=$remote_green_018_review_next_candidate"
    echo "remote_green_module_bind_audit_018_review_phone_run_authorized=$remote_green_018_review_phone_run_authorized"
    echo "remote_green_module_bind_audit_018_review_waiting_supplier_active=$remote_green_018_review_waiting_supplier_active"
    echo "remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values=$remote_green_018_review_role_switch_waiting_supplier_values"
    echo "remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active=$remote_green_018_review_role_switch_waiting_supplier_active"
    echo "remote_green_module_bind_audit_018_review_role_switch_device_links=$remote_green_018_review_role_switch_device_links"
    echo "remote_green_module_bind_audit_018_review_deferred_probe_listed=$remote_green_018_review_deferred_probe_listed"
    echo "remote_green_module_bind_audit_018_review_discriminator_summary=$remote_green_018_review_discriminator_summary"
    echo "remote_green_module_bind_audit_018_review_deferred_probe_detail=$remote_green_018_review_deferred_probe_detail"
    echo "remote_green_module_bind_audit_018_review_deferred_probe_chain_hint=$remote_green_018_review_deferred_probe_chain_hint"
    echo "remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status=$remote_green_018_review_deferred_probe_chain_hint_status"
    echo "remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail=$remote_green_018_review_waiting_supplier_paths_detail"
    echo "remote_green_module_bind_audit_018_review_waiting_supplier_active_detail=$remote_green_018_review_waiting_supplier_active_detail"
    echo "remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail=$remote_green_018_review_role_switch_waiting_supplier_detail"
    echo "remote_green_module_bind_audit_018_review_role_switch_device_link_detail=$remote_green_018_review_role_switch_device_link_detail"
    echo "remote_green_module_bind_audit_018_review_device_link_detail=$remote_green_018_review_device_link_detail"
    echo "remote_green_module_bind_audit_018_review_dp_altmode_detail=$remote_green_018_review_dp_altmode_detail"
    echo "remote_green_module_bind_audit_018_review_effective_authority=$remote_green_018_review_effective_authority"
    echo "remote_green_module_bind_audit_018_review_effective_freshness_result=$remote_green_018_review_effective_freshness_result"
    echo "remote_green_module_bind_audit_018_review_effective_next_result=$remote_green_018_review_effective_next_result"
    echo "remote_green_module_bind_audit_018_review_effective_next_candidate=$remote_green_018_review_effective_next_candidate"
    echo "remote_green_module_bind_audit_018_review_effective_phone_run_authorized=$remote_green_018_review_effective_phone_run_authorized"
    echo "remote_green_module_bind_audit_018_review_effective_waiting_supplier_active=$remote_green_018_review_effective_waiting_supplier_active"
    echo "remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values=$remote_green_018_review_effective_role_switch_waiting_supplier_values"
    echo "remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active=$remote_green_018_review_effective_role_switch_waiting_supplier_active"
    echo "remote_green_module_bind_audit_018_review_effective_role_switch_device_links=$remote_green_018_review_effective_role_switch_device_links"
    echo "remote_green_module_bind_audit_018_review_effective_deferred_probe_listed=$remote_green_018_review_effective_deferred_probe_listed"
    echo "remote_green_module_bind_audit_018_review_effective_discriminator_summary=$remote_green_018_review_effective_discriminator_summary"
    echo "remote_green_module_bind_audit_018_review_effective_deferred_probe_detail=$remote_green_018_review_effective_deferred_probe_detail"
    echo "remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint=$remote_green_018_review_effective_deferred_probe_chain_hint"
    echo "remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status=$remote_green_018_review_effective_deferred_probe_chain_hint_status"
    echo "remote_green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail=$remote_green_018_review_effective_waiting_supplier_paths_detail"
    echo "remote_green_module_bind_audit_018_review_effective_waiting_supplier_active_detail=$remote_green_018_review_effective_waiting_supplier_active_detail"
    echo "remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail=$remote_green_018_review_effective_role_switch_waiting_supplier_detail"
    echo "remote_green_module_bind_audit_018_review_effective_role_switch_device_link_detail=$remote_green_018_review_effective_role_switch_device_link_detail"
    echo "remote_green_module_bind_audit_018_review_effective_device_link_detail=$remote_green_018_review_effective_device_link_detail"
    echo "remote_green_module_bind_audit_018_review_effective_dp_altmode_detail=$remote_green_018_review_effective_dp_altmode_detail"
    echo "remote_mustang_018_review_packet_role_switch_waiting_supplier_values=$remote_review_packet_role_switch_waiting_supplier_values"
    echo "remote_mustang_018_review_packet_role_switch_waiting_supplier_active=$remote_review_packet_role_switch_waiting_supplier_active"
    echo "remote_mustang_018_review_packet_role_switch_device_links=$remote_review_packet_role_switch_device_links"
    echo "remote_mustang_018_review_packet_deferred_probe_detail=$remote_review_packet_deferred_probe_detail"
    echo "remote_mustang_018_review_packet_deferred_probe_chain_hint=$remote_review_packet_deferred_probe_chain_hint"
    echo "remote_mustang_018_review_packet_deferred_probe_chain_hint_status=$remote_review_packet_deferred_probe_chain_hint_status"
    echo "remote_mustang_018_review_packet_waiting_supplier_paths_detail=$remote_review_packet_waiting_supplier_paths_detail"
    echo "remote_mustang_018_review_packet_waiting_supplier_active_detail=$remote_review_packet_waiting_supplier_active_detail"
    echo "remote_mustang_018_review_packet_role_switch_waiting_supplier_detail=$remote_review_packet_role_switch_waiting_supplier_detail"
    echo "remote_mustang_018_review_packet_role_switch_device_link_detail=$remote_review_packet_role_switch_device_link_detail"
    echo "remote_mustang_018_review_packet_device_link_detail=$remote_review_packet_device_link_detail"
    echo "remote_mustang_018_review_packet_dp_altmode_detail=$remote_review_packet_dp_altmode_detail"
    echo "remote_stdout=$LOCAL_RUN_DIR/remote-stdout.txt"
    echo "remote_stderr=$LOCAL_RUN_DIR/remote-stderr.txt"
    echo "scp_stderr=$LOCAL_RUN_DIR/scp-stderr.txt"
} >"$LOCAL_WRAPPER_SUMMARY"

freshness_rc=missing
if [ -x "$FRESHNESS_CHECKER" ]; then
    set +e
    "$FRESHNESS_CHECKER" \
        --summary "$LOCAL_WRAPPER_SUMMARY" \
        --expected-source-ref "$WRAPPER_SOURCE_REF" \
        >"$FRESHNESS_STDOUT_TMP" 2>"$FRESHNESS_STDERR_TMP"
    freshness_rc=$?
    set -e
else
    {
        echo "packet_freshness_result=CHECKER_MISSING"
        echo "freshness_gap_count=1"
        echo "freshness_gaps=freshness_checker_missing"
    } >"$FRESHNESS_STDOUT_TMP"
    echo "ERROR: freshness checker missing or not executable: $FRESHNESS_CHECKER" >"$FRESHNESS_STDERR_TMP"
fi

cp "$FRESHNESS_STDOUT_TMP" "$LOCAL_RUN_DIR/freshness-check.txt"
cp "$FRESHNESS_STDERR_TMP" "$LOCAL_RUN_DIR/freshness-check-stderr.txt"
{
    echo "local_freshness_check_exit_code=$freshness_rc"
    echo "local_freshness_check_file=$LOCAL_RUN_DIR/freshness-check.txt"
    echo "local_freshness_check_stderr=$LOCAL_RUN_DIR/freshness-check-stderr.txt"
    echo "local_packet_freshness_result=$(value_or_missing packet_freshness_result "$FRESHNESS_STDOUT_TMP")"
    echo "local_packet_freshness_gap_count=$(value_or_missing freshness_gap_count "$FRESHNESS_STDOUT_TMP")"
    echo "local_packet_freshness_gaps=$(value_or_missing freshness_gaps "$FRESHNESS_STDOUT_TMP")"
    echo "local_packet_expected_rootfs_source_ref=$(value_or_missing expected_rootfs_source_ref "$FRESHNESS_STDOUT_TMP")"
    echo "local_packet_expected_rootfs_doc_path=$(value_or_missing expected_rootfs_doc_path "$FRESHNESS_STDOUT_TMP")"
    echo "local_packet_remote_d6_rootfs_expected_source_ref_matches=$(value_or_missing remote_d6_rootfs_expected_source_ref_matches "$FRESHNESS_STDOUT_TMP")"
    echo "local_packet_remote_d6_rootfs_expected_doc_path_matches=$(value_or_missing remote_d6_rootfs_expected_doc_path_matches "$FRESHNESS_STDOUT_TMP")"
} >>"$LOCAL_WRAPPER_SUMMARY"

cat "$LOCAL_WRAPPER_SUMMARY"

if [ "$remote_rc" -eq 0 ] || [ "$remote_rc" -eq 3 ]; then
    exit "$remote_rc"
fi

exit 1
