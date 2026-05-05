#!/bin/bash
# Expose OS - verify the P-MUSTANG wake-up packet matches the current checkout.
# @ref LLP 0134#p-mustang - Porcelain packet freshness is host-side bookkeeping; phone work remains attended and claim-gated.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-p-mustang-018-wakeup-packet-current.sh [options]

Checks either a local P-MUSTANG build-machine wake-up packet wrapper summary or
an authoritative packet summary for source-ref freshness and required no-device
handoff artifacts. This script only reads local files and git metadata; it does
not run adb, fastboot, SSH, board edits, lock creation, say, or phone commands.

Options:
  --summary FILE              Local wrapper summary to check.
                              Default: $EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/latest/local-wrapper-summary.txt
  --expected-source-ref REF   Expected current source ref. Default: local git HEAD.
  --expected-rootfs-source-ref REF
                              Expected D6 rootfs source ref. Default: current
                              P-MUSTANG intake default.
  --expected-rootfs-doc-path PATH
                              Expected D6 rootfs decision doc. Default:
                              current P-MUSTANG intake default.
  --allow-unsynced            Do not require sync_remote=yes.
  -h, --help                  Show this help.

Environment:
  EXPOSE_BUILD_ROOT           Build artifact root. Default: $HOME/expose-build.
  P_MUSTANG_EXPECTED_SOURCE_REF
                              Source-ref override for tests.
  P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF
                              Rootfs source-ref override for tests.
  P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH
                              Rootfs decision-doc override for tests.
  P_MUSTANG_PACKET_NOW_UTC    UTC timestamp override for tests.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
SUMMARY_FILE="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/latest/local-wrapper-summary.txt"
EXPECTED_SOURCE_REF="${P_MUSTANG_EXPECTED_SOURCE_REF:-$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null | tr -d '\r' || true)}"
EXPECTED_ROOTFS_SOURCE_REF="${P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF:-}"
EXPECTED_ROOTFS_DOC_PATH="${P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH:-}"
INTAKE_CHECKER="$SCRIPT_DIR/check-p-mustang-max77759-intake.sh"
REQUIRE_SYNC_REMOTE=yes
NOW_UTC="${P_MUSTANG_PACKET_NOW_UTC:-$(date -u +%Y-%m-%dT%H:%M:%SZ)}"
CLAIM_PLAN_APPLY_POLICY=rerun_print_claim_plan_after_operator_returns
D6_CHECKLIST_STATUS_KEYS="lane_identity expose_kernel_active expose_pid1 no_stock_init host_repeatable_boot built_in_display_text keyboard_shell_input rootfs_bundle_review rootfs_write_readback reboot_persistence power_cycle_persistence image_source_partition_recovery_doc non_operator_reproduction evidence_control_transition"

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

script_default_assignment() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '
        $1 == key {
            value = substr($0, length(key) + 2)
            gsub(/^"/, "", value)
            gsub(/"$/, "", value)
            print value
            exit
        }
    ' "$file" 2>/dev/null | tr -d '\r'
}

first_present_value() {
    local file="$1"
    shift
    local key
    local value

    for key in "$@"; do
        value="$(value_or_missing "$key" "$file")"
        if [ "$value" != missing ]; then
            printf '%s\n' "$value"
            return
        fi
    done
    printf 'missing\n'
}

append_csv() {
    local current="$1"
    local value="$2"

    if [ -z "$current" ]; then
        printf '%s\n' "$value"
    else
        printf '%s,%s\n' "$current" "$value"
    fi
}

yn() {
    if [ "$1" = "$2" ]; then
        printf 'yes\n'
    else
        printf 'no\n'
    fi
}

remote_d6_checklist_value() {
    local item="$1"

    if [ "$summary_kind" = wrapper ]; then
        value_or_missing "remote_d6_checklist_${item}_status" "$SUMMARY_FILE"
    else
        value_or_missing "d6_checklist_${item}_status" "$SUMMARY_FILE"
    fi
}

emit_remote_d6_checklist_fields() {
    local item

    echo "remote_d6_prompt_to_artifact_checklist_items=$remote_d6_prompt_to_artifact_checklist_items"
    for item in $D6_CHECKLIST_STATUS_KEYS; do
        echo "remote_d6_checklist_${item}_status=$(remote_d6_checklist_value "$item")"
    done
}

utc_epoch() {
    local timestamp="$1"
    local epoch

    case "$timestamp" in
        ????-??-??T??:??:??Z) ;;
        *) return 1 ;;
    esac

    if epoch="$(date -u -d "$timestamp" +%s 2>/dev/null)"; then
        printf '%s\n' "$epoch"
        return 0
    fi
    if epoch="$(date -u -j -f '%Y-%m-%dT%H:%M:%SZ' "$timestamp" +%s 2>/dev/null)"; then
        printf '%s\n' "$epoch"
        return 0
    fi
    return 1
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --summary)
            [ "$#" -ge 2 ] || { echo "ERROR: --summary requires a value." >&2; exit 2; }
            SUMMARY_FILE="$2"
            shift 2
            ;;
        --expected-source-ref)
            [ "$#" -ge 2 ] || { echo "ERROR: --expected-source-ref requires a value." >&2; exit 2; }
            EXPECTED_SOURCE_REF="$2"
            shift 2
            ;;
        --expected-rootfs-source-ref)
            [ "$#" -ge 2 ] || { echo "ERROR: --expected-rootfs-source-ref requires a value." >&2; exit 2; }
            EXPECTED_ROOTFS_SOURCE_REF="$2"
            shift 2
            ;;
        --expected-rootfs-doc-path)
            [ "$#" -ge 2 ] || { echo "ERROR: --expected-rootfs-doc-path requires a value." >&2; exit 2; }
            EXPECTED_ROOTFS_DOC_PATH="$2"
            shift 2
            ;;
        --allow-unsynced)
            REQUIRE_SYNC_REMOTE=no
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

if [ -z "$EXPECTED_SOURCE_REF" ]; then
    EXPECTED_SOURCE_REF=missing
fi
if [ -z "$EXPECTED_ROOTFS_SOURCE_REF" ]; then
    EXPECTED_ROOTFS_SOURCE_REF="$(script_default_assignment DEFAULT_ROOTFS_SOURCE_REF "$INTAKE_CHECKER")"
fi
if [ -z "$EXPECTED_ROOTFS_SOURCE_REF" ]; then
    EXPECTED_ROOTFS_SOURCE_REF=missing
fi
if [ -z "$EXPECTED_ROOTFS_DOC_PATH" ]; then
    EXPECTED_ROOTFS_DOC_PATH="$(script_default_assignment DEFAULT_ROOTFS_DOC_PATH "$INTAKE_CHECKER")"
fi
if [ -z "$EXPECTED_ROOTFS_DOC_PATH" ]; then
    EXPECTED_ROOTFS_DOC_PATH=missing
fi

if [ ! -f "$SUMMARY_FILE" ]; then
    cat <<EOF
packet_freshness_result=MISSING_SUMMARY
phone_run_authorized=no
touches_phone=no
mutates_board=no
mutates_locks=no
summary_file=$SUMMARY_FILE
expected_source_ref=$EXPECTED_SOURCE_REF
expected_rootfs_source_ref=$EXPECTED_ROOTFS_SOURCE_REF
expected_rootfs_doc_path=$EXPECTED_ROOTFS_DOC_PATH
freshness_gap_count=1
freshness_gaps=summary_missing
EOF
    exit 3
fi

summary_kind=unknown
if [ "$(value_or_missing wrapper_result "$SUMMARY_FILE")" != missing ]; then
    summary_kind=wrapper
elif [ "$(value_or_missing packet_result "$SUMMARY_FILE")" != missing ]; then
    summary_kind=authoritative_packet
fi

if [ "$summary_kind" = wrapper ]; then
    wrapper_result="$(value_or_missing wrapper_result "$SUMMARY_FILE")"
    wrapper_source_ref="$(value_or_missing wrapper_source_ref "$SUMMARY_FILE")"
    remote_source_ref="$(value_or_missing remote_mustang_018_source_ref "$SUMMARY_FILE")"
    remote_attended_preflight_status="$(value_or_missing remote_mustang_018_attended_preflight_status "$SUMMARY_FILE")"
    remote_attended_preflight_gap_count="$(value_or_missing remote_mustang_018_attended_preflight_gap_count "$SUMMARY_FILE")"
    remote_attended_preflight_gaps="$(value_or_missing remote_mustang_018_attended_preflight_gaps "$SUMMARY_FILE")"
    remote_attended_preflight_effective_authority="$(value_or_missing remote_mustang_018_attended_preflight_effective_authority "$SUMMARY_FILE")"
    remote_attended_preflight_effective_status="$(value_or_missing remote_mustang_018_attended_preflight_effective_status "$SUMMARY_FILE")"
    remote_attended_preflight_effective_gap_count="$(value_or_missing remote_mustang_018_attended_preflight_effective_gap_count "$SUMMARY_FILE")"
    remote_attended_preflight_effective_gaps="$(value_or_missing remote_mustang_018_attended_preflight_effective_gaps "$SUMMARY_FILE")"
    sync_remote="$(value_or_missing sync_remote "$SUMMARY_FILE")"
    remote_packet_result="$(value_or_missing remote_packet_result "$SUMMARY_FILE")"
    remote_d6_result="$(value_or_missing remote_d6_audit_result "$SUMMARY_FILE")"
    remote_d6_source_ref="$(value_or_missing remote_d6_audit_source_ref "$SUMMARY_FILE")"
    remote_d6_source_ref_status="$(value_or_missing remote_d6_audit_source_ref_status "$SUMMARY_FILE")"
    remote_d6_pass_count="$(value_or_missing remote_d6_audit_pass_count "$SUMMARY_FILE")"
    remote_d6_gap_count="$(value_or_missing remote_d6_audit_gap_count "$SUMMARY_FILE")"
    remote_d6_gap_keys="$(value_or_missing remote_d6_audit_gap_keys "$SUMMARY_FILE")"
    remote_d6_audit_minimum_next_step="$(value_or_missing remote_d6_audit_minimum_next_step "$SUMMARY_FILE")"
    remote_d6_objective="$(value_or_missing remote_d6_objective "$SUMMARY_FILE")"
    remote_d6_required_deliverables="$(value_or_missing remote_d6_required_deliverables "$SUMMARY_FILE")"
    remote_d6_required_evidence_paths="$(value_or_missing remote_d6_required_evidence_paths "$SUMMARY_FILE")"
    remote_d6_completion_missing_requirements="$(value_or_missing remote_d6_completion_missing_requirements "$SUMMARY_FILE")"
    remote_d6_completion_audit_status="$(value_or_missing remote_d6_completion_audit_status "$SUMMARY_FILE")"
    remote_d6_log="$(value_or_missing remote_d6_audit_log "$SUMMARY_FILE")"
    remote_d6_rootfs_bundle="$(value_or_missing remote_d6_rootfs_bundle "$SUMMARY_FILE")"
    remote_d6_rootfs_expected_source_ref="$(value_or_missing remote_d6_rootfs_expected_source_ref "$SUMMARY_FILE")"
    remote_d6_rootfs_expected_doc_path="$(value_or_missing remote_d6_rootfs_expected_doc_path "$SUMMARY_FILE")"
    remote_d6_gap_summary_result="$(value_or_missing remote_d6_gap_summary_result "$SUMMARY_FILE")"
    remote_d6_gap_minimum_next_step="$(value_or_missing remote_d6_gap_minimum_next_step "$SUMMARY_FILE")"
    remote_candidate_scan_result="$(value_or_missing remote_candidate_scan_result "$SUMMARY_FILE")"
    remote_candidate_scan_scanned="$(value_or_missing remote_candidate_scan_scanned "$SUMMARY_FILE")"
    remote_candidate_scan_ready="$(value_or_missing remote_candidate_scan_ready "$SUMMARY_FILE")"
    remote_candidate_scan_malformed="$(value_or_missing remote_candidate_scan_malformed "$SUMMARY_FILE")"
    remote_candidate_scan_file="$(value_or_missing remote_candidate_scan_file "$SUMMARY_FILE")"
    remote_other_lane_claim_holders="$(value_or_missing remote_other_lane_claim_holders "$SUMMARY_FILE")"
    remote_board_claim_blocker_expiries="$(value_or_missing remote_board_claim_blocker_expiries "$SUMMARY_FILE")"
    remote_lock_blocker_expiries="$(value_or_missing remote_lock_blocker_expiries "$SUMMARY_FILE")"
    remote_board_claim_blocker_expired_resources="$(value_or_missing remote_board_claim_blocker_expired_resources "$SUMMARY_FILE")"
    remote_board_claim_blocker_missing_expiry_resources="$(value_or_missing remote_board_claim_blocker_missing_expiry_resources "$SUMMARY_FILE")"
    remote_lock_blocker_expired_resources="$(value_or_missing remote_lock_blocker_expired_resources "$SUMMARY_FILE")"
    remote_lock_blocker_missing_expiry_resources="$(value_or_missing remote_lock_blocker_missing_expiry_resources "$SUMMARY_FILE")"
    remote_blocking_claims_release_after_utc="$(value_or_missing remote_blocking_claims_release_after_utc "$SUMMARY_FILE")"
    remote_blocker_reason="$(value_or_missing remote_blocker_reason "$SUMMARY_FILE")"
    remote_safe_unattended_action="$(value_or_missing remote_safe_unattended_action "$SUMMARY_FILE")"
    remote_green_lane_status="$(value_or_missing remote_green_lane_status "$SUMMARY_FILE")"
    remote_green_next_operator_action="$(value_or_missing remote_green_next_operator_action "$SUMMARY_FILE")"
    remote_green_supervisor_final_result="$(value_or_missing remote_green_supervisor_final_result "$SUMMARY_FILE")"
    remote_green_supervisor_action_result="$(value_or_missing remote_green_supervisor_action_result "$SUMMARY_FILE")"
    remote_green_supervisor_progress_stale="$(value_or_missing remote_green_supervisor_progress_stale "$SUMMARY_FILE")"
    remote_green_018_summary="$(value_or_missing remote_green_module_bind_audit_018_summary "$SUMMARY_FILE")"
    remote_green_018_summary_source="$(value_or_missing remote_green_module_bind_audit_018_summary_source "$SUMMARY_FILE")"
    remote_green_018_latest_summary="$(value_or_missing remote_green_module_bind_audit_018_latest_summary "$SUMMARY_FILE")"
    remote_green_018_latest_result="$(value_or_missing remote_green_module_bind_audit_018_latest_result "$SUMMARY_FILE")"
    remote_green_018_latest_gate_gap_count="$(value_or_missing remote_green_module_bind_audit_018_latest_gate_gap_count "$SUMMARY_FILE")"
    remote_green_018_latest_age_seconds="$(value_or_missing remote_green_module_bind_audit_018_latest_age_seconds "$SUMMARY_FILE")"
    remote_green_018_latest_stale="$(value_or_missing remote_green_module_bind_audit_018_latest_stale "$SUMMARY_FILE")"
    remote_green_018_latest_stale_threshold_seconds="$(value_or_missing remote_green_module_bind_audit_018_latest_stale_threshold_seconds "$SUMMARY_FILE")"
    remote_green_018_latest_review_present="$(value_or_missing remote_green_module_bind_audit_018_latest_review_present "$SUMMARY_FILE")"
    remote_green_018_latest_probe_init_boot_expected_sha256="$(value_or_missing remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$SUMMARY_FILE")"
    remote_green_018_latest_probe_init_boot_actual_sha256="$(value_or_missing remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 "$SUMMARY_FILE")"
    remote_green_018_latest_artifact_sha256s_expected_sha256="$(value_or_missing remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 "$SUMMARY_FILE")"
    remote_green_018_latest_artifact_sha256s_actual_sha256="$(value_or_missing remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 "$SUMMARY_FILE")"
    remote_green_018_review_current="$(value_or_missing remote_green_module_bind_audit_018_review_current "$SUMMARY_FILE")"
    remote_green_018_review_freshness_result="$(value_or_missing remote_green_module_bind_audit_018_review_freshness_result "$SUMMARY_FILE")"
    remote_green_018_review_result="$(value_or_missing remote_green_module_bind_audit_018_review_result "$SUMMARY_FILE")"
    remote_green_018_review_verdict="$(value_or_missing remote_green_module_bind_audit_018_review_verdict "$SUMMARY_FILE")"
    remote_green_018_review_gap_count="$(value_or_missing remote_green_module_bind_audit_018_review_gap_count "$SUMMARY_FILE")"
    remote_green_018_review_next_result="$(value_or_missing remote_green_module_bind_audit_018_review_next_result "$SUMMARY_FILE")"
    remote_green_018_review_next_candidate="$(value_or_missing remote_green_module_bind_audit_018_review_next_candidate "$SUMMARY_FILE")"
    remote_green_018_review_phone_run_authorized="$(value_or_missing remote_green_module_bind_audit_018_review_phone_run_authorized "$SUMMARY_FILE")"
    remote_green_018_review_waiting_supplier_active="$(value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_active "$SUMMARY_FILE")"
    remote_green_018_review_role_switch_waiting_supplier_values="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$SUMMARY_FILE")"
    remote_green_018_review_role_switch_waiting_supplier_active="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$SUMMARY_FILE")"
    remote_green_018_review_role_switch_device_links="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_device_links "$SUMMARY_FILE")"
    remote_green_018_review_deferred_probe_listed="$(value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_listed "$SUMMARY_FILE")"
    remote_green_018_review_discriminator_summary="$(value_or_missing remote_green_module_bind_audit_018_review_discriminator_summary "$SUMMARY_FILE")"
    remote_green_018_review_deferred_probe_detail="$(value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_detail "$SUMMARY_FILE")"
    remote_green_018_review_deferred_probe_chain_hint="$(value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$SUMMARY_FILE")"
    remote_green_018_review_deferred_probe_chain_hint_status="$(value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$SUMMARY_FILE")"
    remote_green_018_review_waiting_supplier_paths_detail="$(value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$SUMMARY_FILE")"
    remote_green_018_review_waiting_supplier_active_detail="$(value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_active_detail "$SUMMARY_FILE")"
    remote_green_018_review_role_switch_waiting_supplier_detail="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$SUMMARY_FILE")"
    remote_green_018_review_role_switch_device_link_detail="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_device_link_detail "$SUMMARY_FILE")"
    remote_green_018_review_device_link_detail="$(value_or_missing remote_green_module_bind_audit_018_review_device_link_detail "$SUMMARY_FILE")"
    remote_green_018_review_dp_altmode_detail="$(value_or_missing remote_green_module_bind_audit_018_review_dp_altmode_detail "$SUMMARY_FILE")"
    remote_green_018_review_effective_authority="$(value_or_missing remote_green_module_bind_audit_018_review_effective_authority "$SUMMARY_FILE")"
    remote_green_018_review_effective_freshness_result="$(value_or_missing remote_green_module_bind_audit_018_review_effective_freshness_result "$SUMMARY_FILE")"
    remote_green_018_review_effective_next_result="$(value_or_missing remote_green_module_bind_audit_018_review_effective_next_result "$SUMMARY_FILE")"
    remote_green_018_review_effective_next_candidate="$(value_or_missing remote_green_module_bind_audit_018_review_effective_next_candidate "$SUMMARY_FILE")"
    remote_green_018_review_effective_phone_run_authorized="$(value_or_missing remote_green_module_bind_audit_018_review_effective_phone_run_authorized "$SUMMARY_FILE")"
    remote_green_018_review_effective_waiting_supplier_active="$(value_or_missing remote_green_module_bind_audit_018_review_effective_waiting_supplier_active "$SUMMARY_FILE")"
    remote_green_018_review_effective_role_switch_waiting_supplier_values="$(value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values "$SUMMARY_FILE")"
    remote_green_018_review_effective_role_switch_waiting_supplier_active="$(value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active "$SUMMARY_FILE")"
    remote_green_018_review_effective_role_switch_device_links="$(value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_device_links "$SUMMARY_FILE")"
    remote_green_018_review_effective_deferred_probe_listed="$(value_or_missing remote_green_module_bind_audit_018_review_effective_deferred_probe_listed "$SUMMARY_FILE")"
    remote_green_018_review_effective_discriminator_summary="$(value_or_missing remote_green_module_bind_audit_018_review_effective_discriminator_summary "$SUMMARY_FILE")"
    remote_green_018_review_effective_deferred_probe_detail="$(value_or_missing remote_green_module_bind_audit_018_review_effective_deferred_probe_detail "$SUMMARY_FILE")"
    remote_green_018_review_effective_deferred_probe_chain_hint="$(value_or_missing remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$SUMMARY_FILE")"
    remote_green_018_review_effective_deferred_probe_chain_hint_status="$(value_or_missing remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$SUMMARY_FILE")"
    remote_green_018_review_effective_waiting_supplier_paths_detail="$(value_or_missing remote_green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail "$SUMMARY_FILE")"
    remote_green_018_review_effective_waiting_supplier_active_detail="$(value_or_missing remote_green_module_bind_audit_018_review_effective_waiting_supplier_active_detail "$SUMMARY_FILE")"
    remote_green_018_review_effective_role_switch_waiting_supplier_detail="$(value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail "$SUMMARY_FILE")"
    remote_green_018_review_effective_role_switch_device_link_detail="$(value_or_missing remote_green_module_bind_audit_018_review_effective_role_switch_device_link_detail "$SUMMARY_FILE")"
    remote_green_018_review_effective_device_link_detail="$(value_or_missing remote_green_module_bind_audit_018_review_effective_device_link_detail "$SUMMARY_FILE")"
    remote_green_018_review_effective_dp_altmode_detail="$(value_or_missing remote_green_module_bind_audit_018_review_effective_dp_altmode_detail "$SUMMARY_FILE")"
    remote_review_packet_role_switch_waiting_supplier_values="$(value_or_missing remote_mustang_018_review_packet_role_switch_waiting_supplier_values "$SUMMARY_FILE")"
    remote_review_packet_role_switch_waiting_supplier_active="$(value_or_missing remote_mustang_018_review_packet_role_switch_waiting_supplier_active "$SUMMARY_FILE")"
    remote_review_packet_role_switch_device_links="$(value_or_missing remote_mustang_018_review_packet_role_switch_device_links "$SUMMARY_FILE")"
    remote_review_packet_deferred_probe_detail="$(value_or_missing remote_mustang_018_review_packet_deferred_probe_detail "$SUMMARY_FILE")"
    remote_review_packet_deferred_probe_chain_hint="$(value_or_missing remote_mustang_018_review_packet_deferred_probe_chain_hint "$SUMMARY_FILE")"
    remote_review_packet_deferred_probe_chain_hint_status="$(value_or_missing remote_mustang_018_review_packet_deferred_probe_chain_hint_status "$SUMMARY_FILE")"
    remote_review_packet_waiting_supplier_paths_detail="$(value_or_missing remote_mustang_018_review_packet_waiting_supplier_paths_detail "$SUMMARY_FILE")"
    remote_review_packet_waiting_supplier_active_detail="$(value_or_missing remote_mustang_018_review_packet_waiting_supplier_active_detail "$SUMMARY_FILE")"
    remote_review_packet_role_switch_waiting_supplier_detail="$(value_or_missing remote_mustang_018_review_packet_role_switch_waiting_supplier_detail "$SUMMARY_FILE")"
    remote_review_packet_role_switch_device_link_detail="$(value_or_missing remote_mustang_018_review_packet_role_switch_device_link_detail "$SUMMARY_FILE")"
    remote_review_packet_device_link_detail="$(value_or_missing remote_mustang_018_review_packet_device_link_detail "$SUMMARY_FILE")"
    remote_review_packet_dp_altmode_detail="$(value_or_missing remote_mustang_018_review_packet_dp_altmode_detail "$SUMMARY_FILE")"
    remote_claim_plan_since_utc="$(value_or_missing remote_claim_plan_since_utc "$SUMMARY_FILE")"
    remote_claim_plan_expires_utc="$(value_or_missing remote_claim_plan_expires_utc "$SUMMARY_FILE")"
    remote_claim_plan_evidence="$(value_or_missing remote_claim_plan_evidence "$SUMMARY_FILE")"
    remote_claim_plan_evidence_status="$(value_or_missing remote_claim_plan_evidence_status "$SUMMARY_FILE")"
    local_run_dir="$(value_or_missing local_run_dir "$SUMMARY_FILE")"
    local_packet_summary="$(value_or_missing local_packet_summary "$SUMMARY_FILE")"
    local_d6_log="$(value_or_missing local_d6_audit_log "$SUMMARY_FILE")"
    local_d6_gap_file="$(value_or_missing local_d6_audit_gap_file "$SUMMARY_FILE")"
    local_d6_gap_summary_file="$(value_or_missing local_d6_audit_gap_summary_file "$SUMMARY_FILE")"
    local_candidate_scan_file="$(value_or_missing local_candidate_scan_file "$SUMMARY_FILE")"
else
    remote_packet_result="$(value_or_missing packet_result "$SUMMARY_FILE")"
    case "$remote_packet_result" in
        READY_FOR_OPERATOR_CONFIRMATION_AND_ATTENDED_LAUNCHER) wrapper_result=REMOTE_PACKET_READY ;;
        BLOCKED_OPERATOR_OR_CLAIMS) wrapper_result=REMOTE_PACKET_BLOCKED ;;
        *) wrapper_result=ERROR_PACKET_SUMMARY ;;
    esac
    wrapper_source_ref=not_applicable_authoritative_packet
    remote_source_ref="$(value_or_missing mustang_018_source_ref "$SUMMARY_FILE")"
    remote_attended_preflight_status="$(value_or_missing mustang_018_attended_preflight_status "$SUMMARY_FILE")"
    remote_attended_preflight_gap_count="$(value_or_missing mustang_018_attended_preflight_gap_count "$SUMMARY_FILE")"
    remote_attended_preflight_gaps="$(value_or_missing mustang_018_attended_preflight_gaps "$SUMMARY_FILE")"
    remote_attended_preflight_effective_authority="$(value_or_missing attended_preflight_effective_authority "$SUMMARY_FILE")"
    remote_attended_preflight_effective_status="$(value_or_missing attended_preflight_effective_status "$SUMMARY_FILE")"
    remote_attended_preflight_effective_gap_count="$(value_or_missing attended_preflight_effective_gap_count "$SUMMARY_FILE")"
    remote_attended_preflight_effective_gaps="$(value_or_missing attended_preflight_effective_gaps "$SUMMARY_FILE")"
    sync_remote=not_applicable_authoritative_packet
    remote_d6_result="$(value_or_missing d6_audit_result "$SUMMARY_FILE")"
    remote_d6_source_ref="$(value_or_missing d6_audit_source_ref "$SUMMARY_FILE")"
    remote_d6_source_ref_status="$(value_or_missing d6_audit_source_ref_status "$SUMMARY_FILE")"
    remote_d6_pass_count="$(value_or_missing d6_audit_pass_count "$SUMMARY_FILE")"
    remote_d6_gap_count="$(value_or_missing d6_audit_gap_count "$SUMMARY_FILE")"
    remote_d6_gap_keys="$(value_or_missing d6_audit_gap_keys "$SUMMARY_FILE")"
    remote_d6_audit_minimum_next_step="$(value_or_missing d6_audit_minimum_next_step "$SUMMARY_FILE")"
    remote_d6_objective="$(value_or_missing d6_objective "$SUMMARY_FILE")"
    remote_d6_required_deliverables="$(value_or_missing d6_required_deliverables "$SUMMARY_FILE")"
    remote_d6_required_evidence_paths="$(value_or_missing d6_required_evidence_paths "$SUMMARY_FILE")"
    remote_d6_completion_missing_requirements="$(value_or_missing d6_completion_missing_requirements "$SUMMARY_FILE")"
    remote_d6_completion_audit_status="$(value_or_missing d6_completion_audit_status "$SUMMARY_FILE")"
    remote_d6_log="$(value_or_missing d6_audit_log "$SUMMARY_FILE")"
    remote_d6_rootfs_bundle="$(value_or_missing d6_rootfs_bundle "$SUMMARY_FILE")"
    remote_d6_rootfs_expected_source_ref="$(value_or_missing d6_rootfs_expected_source_ref "$SUMMARY_FILE")"
    remote_d6_rootfs_expected_doc_path="$(value_or_missing d6_rootfs_expected_doc_path "$SUMMARY_FILE")"
    remote_d6_gap_summary_result="$(value_or_missing d6_gap_summary_result "$SUMMARY_FILE")"
    remote_d6_gap_minimum_next_step="$(value_or_missing d6_gap_minimum_next_step "$SUMMARY_FILE")"
    remote_candidate_scan_result="$(value_or_missing candidate_scan_result "$SUMMARY_FILE")"
    remote_candidate_scan_scanned="$(value_or_missing candidate_scan_scanned "$SUMMARY_FILE")"
    remote_candidate_scan_ready="$(value_or_missing candidate_scan_ready "$SUMMARY_FILE")"
    remote_candidate_scan_malformed="$(value_or_missing candidate_scan_malformed "$SUMMARY_FILE")"
    remote_candidate_scan_file="$(value_or_missing candidate_scan_file "$SUMMARY_FILE")"
    remote_other_lane_claim_holders="$(value_or_missing other_lane_claim_holders "$SUMMARY_FILE")"
    remote_board_claim_blocker_expiries="$(first_present_value "$SUMMARY_FILE" remote_board_claim_blocker_expiries board_claim_blocker_expiries)"
    remote_lock_blocker_expiries="$(first_present_value "$SUMMARY_FILE" remote_lock_blocker_expiries lock_blocker_expiries)"
    remote_board_claim_blocker_expired_resources="$(first_present_value "$SUMMARY_FILE" remote_board_claim_blocker_expired_resources board_claim_blocker_expired_resources)"
    remote_board_claim_blocker_missing_expiry_resources="$(first_present_value "$SUMMARY_FILE" remote_board_claim_blocker_missing_expiry_resources board_claim_blocker_missing_expiry_resources)"
    remote_lock_blocker_expired_resources="$(first_present_value "$SUMMARY_FILE" remote_lock_blocker_expired_resources lock_blocker_expired_resources)"
    remote_lock_blocker_missing_expiry_resources="$(first_present_value "$SUMMARY_FILE" remote_lock_blocker_missing_expiry_resources lock_blocker_missing_expiry_resources)"
    remote_blocking_claims_release_after_utc="$(first_present_value "$SUMMARY_FILE" remote_blocking_claims_release_after_utc blocking_claims_release_after_utc)"
    remote_blocker_reason="$(value_or_missing blocker_reason "$SUMMARY_FILE")"
    remote_safe_unattended_action="$(value_or_missing safe_unattended_action "$SUMMARY_FILE")"
    remote_green_lane_status="$(value_or_missing green_lane_status "$SUMMARY_FILE")"
    remote_green_next_operator_action="$(value_or_missing green_next_operator_action "$SUMMARY_FILE")"
    remote_green_supervisor_final_result="$(value_or_missing green_supervisor_final_result "$SUMMARY_FILE")"
    remote_green_supervisor_action_result="$(value_or_missing green_supervisor_action_result "$SUMMARY_FILE")"
    remote_green_supervisor_progress_stale="$(value_or_missing green_supervisor_progress_stale "$SUMMARY_FILE")"
    remote_green_018_summary="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_summary green_module_bind_audit_018_summary)"
    remote_green_018_summary_source="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_summary_source green_module_bind_audit_018_summary_source)"
    remote_green_018_latest_summary="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_summary green_module_bind_audit_018_latest_summary)"
    remote_green_018_latest_result="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_result green_module_bind_audit_018_latest_result)"
    remote_green_018_latest_gate_gap_count="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_gate_gap_count green_module_bind_audit_018_latest_gate_gap_count)"
    remote_green_018_latest_age_seconds="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_age_seconds green_module_bind_audit_018_latest_age_seconds)"
    remote_green_018_latest_stale="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_stale green_module_bind_audit_018_latest_stale)"
    remote_green_018_latest_stale_threshold_seconds="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_stale_threshold_seconds green_module_bind_audit_018_latest_stale_threshold_seconds)"
    remote_green_018_latest_review_present="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_review_present green_module_bind_audit_018_latest_review_present)"
    remote_green_018_latest_probe_init_boot_expected_sha256="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 green_module_bind_audit_018_latest_probe_init_boot_expected_sha256)"
    remote_green_018_latest_probe_init_boot_actual_sha256="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 green_module_bind_audit_018_latest_probe_init_boot_actual_sha256)"
    remote_green_018_latest_artifact_sha256s_expected_sha256="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256)"
    remote_green_018_latest_artifact_sha256s_actual_sha256="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256)"
    remote_green_018_review_current="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_current green_module_bind_audit_018_review_current)"
    remote_green_018_review_freshness_result="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_freshness_result green_module_bind_audit_018_review_freshness_result)"
    remote_green_018_review_result="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_result green_module_bind_audit_018_review_result)"
    remote_green_018_review_verdict="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_verdict green_module_bind_audit_018_review_verdict)"
    remote_green_018_review_gap_count="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_gap_count green_module_bind_audit_018_review_gap_count)"
    remote_green_018_review_next_result="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_next_result green_module_bind_audit_018_review_next_result)"
    remote_green_018_review_next_candidate="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_next_candidate green_module_bind_audit_018_review_next_candidate)"
    remote_green_018_review_phone_run_authorized="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_phone_run_authorized green_module_bind_audit_018_review_phone_run_authorized)"
    remote_green_018_review_waiting_supplier_active="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_waiting_supplier_active green_module_bind_audit_018_review_waiting_supplier_active)"
    remote_green_018_review_role_switch_waiting_supplier_values="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values green_module_bind_audit_018_review_role_switch_waiting_supplier_values)"
    remote_green_018_review_role_switch_waiting_supplier_active="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active green_module_bind_audit_018_review_role_switch_waiting_supplier_active)"
    remote_green_018_review_role_switch_device_links="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_role_switch_device_links green_module_bind_audit_018_review_role_switch_device_links)"
    remote_green_018_review_deferred_probe_listed="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_deferred_probe_listed green_module_bind_audit_018_review_deferred_probe_listed)"
    remote_green_018_review_discriminator_summary="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_discriminator_summary green_module_bind_audit_018_review_discriminator_summary)"
    remote_green_018_review_deferred_probe_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_deferred_probe_detail green_module_bind_audit_018_review_deferred_probe_detail)"
    remote_green_018_review_deferred_probe_chain_hint="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_deferred_probe_chain_hint green_module_bind_audit_018_review_deferred_probe_chain_hint)"
    remote_green_018_review_deferred_probe_chain_hint_status="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status green_module_bind_audit_018_review_deferred_probe_chain_hint_status)"
    remote_green_018_review_waiting_supplier_paths_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail green_module_bind_audit_018_review_waiting_supplier_paths_detail)"
    remote_green_018_review_waiting_supplier_active_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_waiting_supplier_active_detail green_module_bind_audit_018_review_waiting_supplier_active_detail)"
    remote_green_018_review_role_switch_waiting_supplier_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail green_module_bind_audit_018_review_role_switch_waiting_supplier_detail)"
    remote_green_018_review_role_switch_device_link_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_role_switch_device_link_detail green_module_bind_audit_018_review_role_switch_device_link_detail)"
    remote_green_018_review_device_link_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_device_link_detail green_module_bind_audit_018_review_device_link_detail)"
    remote_green_018_review_dp_altmode_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_dp_altmode_detail green_module_bind_audit_018_review_dp_altmode_detail)"
    remote_green_018_review_effective_authority="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_authority green_module_bind_audit_018_review_effective_authority)"
    remote_green_018_review_effective_freshness_result="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_freshness_result green_module_bind_audit_018_review_effective_freshness_result)"
    remote_green_018_review_effective_next_result="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_next_result green_module_bind_audit_018_review_effective_next_result)"
    remote_green_018_review_effective_next_candidate="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_next_candidate green_module_bind_audit_018_review_effective_next_candidate)"
    remote_green_018_review_effective_phone_run_authorized="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_phone_run_authorized green_module_bind_audit_018_review_effective_phone_run_authorized)"
    remote_green_018_review_effective_waiting_supplier_active="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_waiting_supplier_active green_module_bind_audit_018_review_effective_waiting_supplier_active)"
    remote_green_018_review_effective_role_switch_waiting_supplier_values="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values)"
    remote_green_018_review_effective_role_switch_waiting_supplier_active="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active)"
    remote_green_018_review_effective_role_switch_device_links="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_role_switch_device_links green_module_bind_audit_018_review_effective_role_switch_device_links)"
    remote_green_018_review_effective_deferred_probe_listed="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_deferred_probe_listed green_module_bind_audit_018_review_effective_deferred_probe_listed)"
    remote_green_018_review_effective_discriminator_summary="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_discriminator_summary green_module_bind_audit_018_review_effective_discriminator_summary)"
    remote_green_018_review_effective_deferred_probe_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_deferred_probe_detail green_module_bind_audit_018_review_effective_deferred_probe_detail)"
    remote_green_018_review_effective_deferred_probe_chain_hint="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint green_module_bind_audit_018_review_effective_deferred_probe_chain_hint)"
    remote_green_018_review_effective_deferred_probe_chain_hint_status="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status)"
    remote_green_018_review_effective_waiting_supplier_paths_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail)"
    remote_green_018_review_effective_waiting_supplier_active_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_waiting_supplier_active_detail green_module_bind_audit_018_review_effective_waiting_supplier_active_detail)"
    remote_green_018_review_effective_role_switch_waiting_supplier_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail)"
    remote_green_018_review_effective_role_switch_device_link_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_role_switch_device_link_detail green_module_bind_audit_018_review_effective_role_switch_device_link_detail)"
    remote_green_018_review_effective_device_link_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_device_link_detail green_module_bind_audit_018_review_effective_device_link_detail)"
    remote_green_018_review_effective_dp_altmode_detail="$(first_present_value "$SUMMARY_FILE" remote_green_module_bind_audit_018_review_effective_dp_altmode_detail green_module_bind_audit_018_review_effective_dp_altmode_detail)"
    remote_review_packet_role_switch_waiting_supplier_values="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_values "$SUMMARY_FILE")"
    remote_review_packet_role_switch_waiting_supplier_active="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_active "$SUMMARY_FILE")"
    remote_review_packet_role_switch_device_links="$(value_or_missing mustang_018_review_packet_role_switch_device_links "$SUMMARY_FILE")"
    remote_review_packet_deferred_probe_detail="$(value_or_missing mustang_018_review_packet_deferred_probe_detail "$SUMMARY_FILE")"
    remote_review_packet_deferred_probe_chain_hint="$(value_or_missing mustang_018_review_packet_deferred_probe_chain_hint "$SUMMARY_FILE")"
    remote_review_packet_deferred_probe_chain_hint_status="$(value_or_missing mustang_018_review_packet_deferred_probe_chain_hint_status "$SUMMARY_FILE")"
    remote_review_packet_waiting_supplier_paths_detail="$(value_or_missing mustang_018_review_packet_waiting_supplier_paths_detail "$SUMMARY_FILE")"
    remote_review_packet_waiting_supplier_active_detail="$(value_or_missing mustang_018_review_packet_waiting_supplier_active_detail "$SUMMARY_FILE")"
    remote_review_packet_role_switch_waiting_supplier_detail="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_detail "$SUMMARY_FILE")"
    remote_review_packet_role_switch_device_link_detail="$(value_or_missing mustang_018_review_packet_role_switch_device_link_detail "$SUMMARY_FILE")"
    remote_review_packet_device_link_detail="$(value_or_missing mustang_018_review_packet_device_link_detail "$SUMMARY_FILE")"
    remote_review_packet_dp_altmode_detail="$(value_or_missing mustang_018_review_packet_dp_altmode_detail "$SUMMARY_FILE")"
    remote_claim_plan_since_utc="$(value_or_missing claim_plan_since_utc "$SUMMARY_FILE")"
    remote_claim_plan_expires_utc="$(value_or_missing claim_plan_expires_utc "$SUMMARY_FILE")"
    remote_claim_plan_evidence="$(value_or_missing claim_plan_evidence "$SUMMARY_FILE")"
    remote_claim_plan_evidence_status="$(value_or_missing claim_plan_evidence_status "$SUMMARY_FILE")"
    local_run_dir="$(value_or_missing run_dir "$SUMMARY_FILE")"
    local_packet_summary="$(value_or_missing summary_file "$SUMMARY_FILE")"
    [ "$local_packet_summary" != missing ] || local_packet_summary="$SUMMARY_FILE"
    local_d6_log="$(value_or_missing d6_audit_log "$SUMMARY_FILE")"
    local_d6_gap_file="$(value_or_missing d6_audit_gap_file "$SUMMARY_FILE")"
    local_d6_gap_summary_file="$(value_or_missing d6_audit_gap_summary_file "$SUMMARY_FILE")"
    local_candidate_scan_file="$(value_or_missing candidate_scan_file "$SUMMARY_FILE")"
fi

if [ "$summary_kind" = wrapper ]; then
    wrapper_source_ref_matches="$(yn "$wrapper_source_ref" "$EXPECTED_SOURCE_REF")"
else
    wrapper_source_ref_matches=not_applicable
fi
remote_source_ref_matches="$(yn "$remote_source_ref" "$EXPECTED_SOURCE_REF")"
remote_d6_rootfs_expected_source_ref_matches="$(yn "$remote_d6_rootfs_expected_source_ref" "$EXPECTED_ROOTFS_SOURCE_REF")"
remote_d6_rootfs_expected_doc_path_matches="$(yn "$remote_d6_rootfs_expected_doc_path" "$EXPECTED_ROOTFS_DOC_PATH")"
if [ "$summary_kind" = wrapper ]; then
    remote_d6_prompt_to_artifact_checklist_items="$(value_or_missing remote_d6_prompt_to_artifact_checklist_items "$SUMMARY_FILE")"
else
    remote_d6_prompt_to_artifact_checklist_items="$(value_or_missing d6_prompt_to_artifact_checklist_items "$SUMMARY_FILE")"
fi
if [ "$summary_kind" = authoritative_packet ] || [ "$REQUIRE_SYNC_REMOTE" = no ] || [ "$sync_remote" = yes ]; then
    sync_remote_ok=yes
else
    sync_remote_ok=no
fi

case "$wrapper_result" in
    REMOTE_PACKET_READY|REMOTE_PACKET_BLOCKED) wrapper_result_ok=yes ;;
    *) wrapper_result_ok=no ;;
esac

if [ -f "$local_packet_summary" ]; then
    local_packet_summary_exists=yes
else
    local_packet_summary_exists=no
fi

if [ -f "$local_d6_log" ]; then
    local_d6_log_exists=yes
else
    local_d6_log_exists=no
fi

if [ -f "$local_d6_gap_file" ]; then
    local_d6_gap_file_exists=yes
else
    local_d6_gap_file_exists=no
fi

if [ -f "$local_d6_gap_summary_file" ]; then
    local_d6_gap_summary_file_exists=yes
else
    local_d6_gap_summary_file_exists=no
fi

if [ -f "$local_candidate_scan_file" ]; then
    local_candidate_scan_file_exists=yes
else
    local_candidate_scan_file_exists=no
fi

claim_plan_expiry_status=missing
claim_plan_now_epoch=missing
claim_plan_expires_epoch=missing
if [ "$remote_claim_plan_expires_utc" != missing ]; then
    if claim_plan_now_epoch="$(utc_epoch "$NOW_UTC")"; then
        if claim_plan_expires_epoch="$(utc_epoch "$remote_claim_plan_expires_utc")"; then
            if [ "$claim_plan_now_epoch" -lt "$claim_plan_expires_epoch" ]; then
                claim_plan_expiry_status=active
            else
                claim_plan_expiry_status=expired
            fi
        else
            claim_plan_expiry_status=expires_unparseable
        fi
    else
        claim_plan_expiry_status=now_unparseable
    fi
fi

freshness_gaps=""
[ "$EXPECTED_SOURCE_REF" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" expected_source_ref_missing)"
[ "$EXPECTED_ROOTFS_SOURCE_REF" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" expected_rootfs_source_ref_missing)"
[ "$EXPECTED_ROOTFS_DOC_PATH" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" expected_rootfs_doc_path_missing)"
if [ "$summary_kind" = wrapper ]; then
    [ "$wrapper_source_ref_matches" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" wrapper_source_ref_mismatch)"
elif [ "$summary_kind" = authoritative_packet ]; then
    :
else
    freshness_gaps="$(append_csv "$freshness_gaps" summary_kind_unknown)"
fi
[ "$remote_source_ref_matches" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_source_ref_mismatch)"
[ "$sync_remote_ok" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" sync_remote_not_yes)"
[ "$wrapper_result_ok" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" wrapper_result_not_ready_or_blocked)"
[ "$remote_attended_preflight_effective_authority" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_attended_preflight_effective_authority_missing)"
[ "$remote_attended_preflight_effective_status" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_attended_preflight_effective_status_missing)"
[ "$remote_attended_preflight_effective_gap_count" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_attended_preflight_effective_gap_count_missing)"
[ "$local_packet_summary_exists" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" local_packet_summary_missing)"
[ "$local_d6_gap_file_exists" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" local_d6_audit_gap_file_missing)"
[ "$local_d6_gap_summary_file_exists" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" local_d6_audit_gap_summary_file_missing)"
[ "$remote_d6_source_ref" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_audit_source_ref_missing)"
[ "$remote_d6_source_ref_status" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_audit_source_ref_status_missing)"
[ "$remote_d6_pass_count" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_audit_pass_count_missing)"
[ "$remote_d6_audit_minimum_next_step" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_audit_minimum_next_step_missing)"
[ "$remote_d6_completion_audit_status" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_completion_audit_status_missing)"
[ "$remote_d6_rootfs_bundle" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_rootfs_bundle_missing)"
[ "$remote_d6_rootfs_expected_source_ref" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_rootfs_expected_source_ref_missing)"
[ "$remote_d6_rootfs_expected_doc_path" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_rootfs_expected_doc_path_missing)"
if [ "$EXPECTED_ROOTFS_SOURCE_REF" != missing ] && [ "$remote_d6_rootfs_expected_source_ref" != missing ]; then
    [ "$remote_d6_rootfs_expected_source_ref_matches" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_rootfs_expected_source_ref_mismatch)"
fi
if [ "$EXPECTED_ROOTFS_DOC_PATH" != missing ] && [ "$remote_d6_rootfs_expected_doc_path" != missing ]; then
    [ "$remote_d6_rootfs_expected_doc_path_matches" = yes ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_rootfs_expected_doc_path_mismatch)"
fi
[ "$remote_d6_gap_summary_result" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_d6_gap_summary_missing)"
[ "$remote_candidate_scan_result" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_candidate_scan_result_missing)"
[ "$remote_green_018_latest_stale" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_green_018_latest_stale_missing)"
[ "$remote_green_018_review_freshness_result" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_green_018_review_freshness_result_missing)"
[ "$remote_green_018_review_effective_next_result" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_green_018_review_effective_next_result_missing)"
[ "$remote_green_018_review_effective_discriminator_summary" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_green_018_review_effective_discriminator_summary_missing)"
[ "$remote_claim_plan_since_utc" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_claim_plan_since_utc_missing)"
[ "$remote_claim_plan_expires_utc" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_claim_plan_expires_utc_missing)"
case "$claim_plan_expiry_status" in
    active) ;;
    expired) freshness_gaps="$(append_csv "$freshness_gaps" claim_plan_expired)" ;;
    expires_unparseable) freshness_gaps="$(append_csv "$freshness_gaps" claim_plan_expires_utc_unparseable)" ;;
    now_unparseable) freshness_gaps="$(append_csv "$freshness_gaps" claim_plan_now_utc_unparseable)" ;;
    *) ;;
esac
[ "$remote_claim_plan_evidence" != missing ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_claim_plan_evidence_missing)"
[ "$remote_claim_plan_evidence_status" = present ] || freshness_gaps="$(append_csv "$freshness_gaps" remote_claim_plan_evidence_not_present)"

if [ -z "$freshness_gaps" ]; then
    freshness_result=CURRENT
    freshness_gap_count=0
    freshness_gaps=none
else
    freshness_result=STALE_OR_INCOMPLETE
    freshness_gap_count="$(printf '%s\n' "$freshness_gaps" | awk -F, '{ print NF }')"
fi

cat <<EOF
packet_freshness_result=$freshness_result
phone_run_authorized=no
touches_phone=no
mutates_board=no
mutates_locks=no
summary_file=$SUMMARY_FILE
summary_kind=$summary_kind
expected_source_ref=$EXPECTED_SOURCE_REF
expected_rootfs_source_ref=$EXPECTED_ROOTFS_SOURCE_REF
expected_rootfs_doc_path=$EXPECTED_ROOTFS_DOC_PATH
wrapper_source_ref=$wrapper_source_ref
remote_mustang_018_source_ref=$remote_source_ref
wrapper_source_ref_matches=$wrapper_source_ref_matches
remote_source_ref_matches=$remote_source_ref_matches
remote_d6_rootfs_expected_source_ref_matches=$remote_d6_rootfs_expected_source_ref_matches
remote_d6_rootfs_expected_doc_path_matches=$remote_d6_rootfs_expected_doc_path_matches
sync_remote=$sync_remote
sync_remote_required=$REQUIRE_SYNC_REMOTE
sync_remote_ok=$sync_remote_ok
wrapper_result=$wrapper_result
wrapper_result_ok=$wrapper_result_ok
remote_packet_result=$remote_packet_result
remote_mustang_018_attended_preflight_status=$remote_attended_preflight_status
remote_mustang_018_attended_preflight_gap_count=$remote_attended_preflight_gap_count
remote_mustang_018_attended_preflight_gaps=$remote_attended_preflight_gaps
remote_mustang_018_attended_preflight_effective_authority=$remote_attended_preflight_effective_authority
remote_mustang_018_attended_preflight_effective_status=$remote_attended_preflight_effective_status
remote_mustang_018_attended_preflight_effective_gap_count=$remote_attended_preflight_effective_gap_count
remote_mustang_018_attended_preflight_effective_gaps=$remote_attended_preflight_effective_gaps
remote_d6_audit_result=$remote_d6_result
remote_d6_audit_source_ref=$remote_d6_source_ref
remote_d6_audit_source_ref_status=$remote_d6_source_ref_status
remote_d6_audit_pass_count=$remote_d6_pass_count
remote_d6_audit_gap_count=$remote_d6_gap_count
remote_d6_audit_gap_keys=$remote_d6_gap_keys
remote_d6_audit_minimum_next_step=$remote_d6_audit_minimum_next_step
remote_d6_objective=$remote_d6_objective
remote_d6_required_deliverables=$remote_d6_required_deliverables
remote_d6_required_evidence_paths=$remote_d6_required_evidence_paths
remote_d6_completion_missing_requirements=$remote_d6_completion_missing_requirements
remote_d6_completion_audit_status=$remote_d6_completion_audit_status
remote_d6_audit_log=$remote_d6_log
remote_d6_rootfs_bundle=$remote_d6_rootfs_bundle
remote_d6_rootfs_expected_source_ref=$remote_d6_rootfs_expected_source_ref
remote_d6_rootfs_expected_doc_path=$remote_d6_rootfs_expected_doc_path
remote_d6_gap_summary_result=$remote_d6_gap_summary_result
remote_d6_gap_minimum_next_step=$remote_d6_gap_minimum_next_step
EOF
emit_remote_d6_checklist_fields
cat <<EOF
remote_candidate_scan_result=$remote_candidate_scan_result
remote_candidate_scan_scanned=$remote_candidate_scan_scanned
remote_candidate_scan_ready=$remote_candidate_scan_ready
remote_candidate_scan_malformed=$remote_candidate_scan_malformed
remote_candidate_scan_file=$remote_candidate_scan_file
remote_other_lane_claim_holders=$remote_other_lane_claim_holders
remote_board_claim_blocker_expiries=$remote_board_claim_blocker_expiries
remote_lock_blocker_expiries=$remote_lock_blocker_expiries
remote_board_claim_blocker_expired_resources=$remote_board_claim_blocker_expired_resources
remote_board_claim_blocker_missing_expiry_resources=$remote_board_claim_blocker_missing_expiry_resources
remote_lock_blocker_expired_resources=$remote_lock_blocker_expired_resources
remote_lock_blocker_missing_expiry_resources=$remote_lock_blocker_missing_expiry_resources
remote_blocking_claims_release_after_utc=$remote_blocking_claims_release_after_utc
remote_blocker_reason=$remote_blocker_reason
remote_safe_unattended_action=$remote_safe_unattended_action
remote_green_lane_status=$remote_green_lane_status
remote_green_next_operator_action=$remote_green_next_operator_action
remote_green_supervisor_final_result=$remote_green_supervisor_final_result
remote_green_supervisor_action_result=$remote_green_supervisor_action_result
remote_green_supervisor_progress_stale=$remote_green_supervisor_progress_stale
remote_green_module_bind_audit_018_summary=$remote_green_018_summary
remote_green_module_bind_audit_018_summary_source=$remote_green_018_summary_source
remote_green_module_bind_audit_018_latest_summary=$remote_green_018_latest_summary
remote_green_module_bind_audit_018_latest_result=$remote_green_018_latest_result
remote_green_module_bind_audit_018_latest_gate_gap_count=$remote_green_018_latest_gate_gap_count
remote_green_module_bind_audit_018_latest_age_seconds=$remote_green_018_latest_age_seconds
remote_green_module_bind_audit_018_latest_stale=$remote_green_018_latest_stale
remote_green_module_bind_audit_018_latest_stale_threshold_seconds=$remote_green_018_latest_stale_threshold_seconds
remote_green_module_bind_audit_018_latest_review_present=$remote_green_018_latest_review_present
remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=$remote_green_018_latest_probe_init_boot_expected_sha256
remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256=$remote_green_018_latest_probe_init_boot_actual_sha256
remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=$remote_green_018_latest_artifact_sha256s_expected_sha256
remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256=$remote_green_018_latest_artifact_sha256s_actual_sha256
remote_green_module_bind_audit_018_review_current=$remote_green_018_review_current
remote_green_module_bind_audit_018_review_freshness_result=$remote_green_018_review_freshness_result
remote_green_module_bind_audit_018_review_result=$remote_green_018_review_result
remote_green_module_bind_audit_018_review_verdict=$remote_green_018_review_verdict
remote_green_module_bind_audit_018_review_gap_count=$remote_green_018_review_gap_count
remote_green_module_bind_audit_018_review_next_result=$remote_green_018_review_next_result
remote_green_module_bind_audit_018_review_next_candidate=$remote_green_018_review_next_candidate
remote_green_module_bind_audit_018_review_phone_run_authorized=$remote_green_018_review_phone_run_authorized
remote_green_module_bind_audit_018_review_waiting_supplier_active=$remote_green_018_review_waiting_supplier_active
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values=$remote_green_018_review_role_switch_waiting_supplier_values
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active=$remote_green_018_review_role_switch_waiting_supplier_active
remote_green_module_bind_audit_018_review_role_switch_device_links=$remote_green_018_review_role_switch_device_links
remote_green_module_bind_audit_018_review_deferred_probe_listed=$remote_green_018_review_deferred_probe_listed
remote_green_module_bind_audit_018_review_discriminator_summary=$remote_green_018_review_discriminator_summary
remote_green_module_bind_audit_018_review_deferred_probe_detail=$remote_green_018_review_deferred_probe_detail
remote_green_module_bind_audit_018_review_deferred_probe_chain_hint=$remote_green_018_review_deferred_probe_chain_hint
remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status=$remote_green_018_review_deferred_probe_chain_hint_status
remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail=$remote_green_018_review_waiting_supplier_paths_detail
remote_green_module_bind_audit_018_review_waiting_supplier_active_detail=$remote_green_018_review_waiting_supplier_active_detail
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail=$remote_green_018_review_role_switch_waiting_supplier_detail
remote_green_module_bind_audit_018_review_role_switch_device_link_detail=$remote_green_018_review_role_switch_device_link_detail
remote_green_module_bind_audit_018_review_device_link_detail=$remote_green_018_review_device_link_detail
remote_green_module_bind_audit_018_review_dp_altmode_detail=$remote_green_018_review_dp_altmode_detail
remote_green_module_bind_audit_018_review_effective_authority=$remote_green_018_review_effective_authority
remote_green_module_bind_audit_018_review_effective_freshness_result=$remote_green_018_review_effective_freshness_result
remote_green_module_bind_audit_018_review_effective_next_result=$remote_green_018_review_effective_next_result
remote_green_module_bind_audit_018_review_effective_next_candidate=$remote_green_018_review_effective_next_candidate
remote_green_module_bind_audit_018_review_effective_phone_run_authorized=$remote_green_018_review_effective_phone_run_authorized
remote_green_module_bind_audit_018_review_effective_waiting_supplier_active=$remote_green_018_review_effective_waiting_supplier_active
remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values=$remote_green_018_review_effective_role_switch_waiting_supplier_values
remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active=$remote_green_018_review_effective_role_switch_waiting_supplier_active
remote_green_module_bind_audit_018_review_effective_role_switch_device_links=$remote_green_018_review_effective_role_switch_device_links
remote_green_module_bind_audit_018_review_effective_deferred_probe_listed=$remote_green_018_review_effective_deferred_probe_listed
remote_green_module_bind_audit_018_review_effective_discriminator_summary=$remote_green_018_review_effective_discriminator_summary
remote_green_module_bind_audit_018_review_effective_deferred_probe_detail=$remote_green_018_review_effective_deferred_probe_detail
remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint=$remote_green_018_review_effective_deferred_probe_chain_hint
remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status=$remote_green_018_review_effective_deferred_probe_chain_hint_status
remote_green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail=$remote_green_018_review_effective_waiting_supplier_paths_detail
remote_green_module_bind_audit_018_review_effective_waiting_supplier_active_detail=$remote_green_018_review_effective_waiting_supplier_active_detail
remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail=$remote_green_018_review_effective_role_switch_waiting_supplier_detail
remote_green_module_bind_audit_018_review_effective_role_switch_device_link_detail=$remote_green_018_review_effective_role_switch_device_link_detail
remote_green_module_bind_audit_018_review_effective_device_link_detail=$remote_green_018_review_effective_device_link_detail
remote_green_module_bind_audit_018_review_effective_dp_altmode_detail=$remote_green_018_review_effective_dp_altmode_detail
remote_mustang_018_review_packet_role_switch_waiting_supplier_values=$remote_review_packet_role_switch_waiting_supplier_values
remote_mustang_018_review_packet_role_switch_waiting_supplier_active=$remote_review_packet_role_switch_waiting_supplier_active
remote_mustang_018_review_packet_role_switch_device_links=$remote_review_packet_role_switch_device_links
remote_mustang_018_review_packet_deferred_probe_detail=$remote_review_packet_deferred_probe_detail
remote_mustang_018_review_packet_deferred_probe_chain_hint=$remote_review_packet_deferred_probe_chain_hint
remote_mustang_018_review_packet_deferred_probe_chain_hint_status=$remote_review_packet_deferred_probe_chain_hint_status
remote_mustang_018_review_packet_waiting_supplier_paths_detail=$remote_review_packet_waiting_supplier_paths_detail
remote_mustang_018_review_packet_waiting_supplier_active_detail=$remote_review_packet_waiting_supplier_active_detail
remote_mustang_018_review_packet_role_switch_waiting_supplier_detail=$remote_review_packet_role_switch_waiting_supplier_detail
remote_mustang_018_review_packet_role_switch_device_link_detail=$remote_review_packet_role_switch_device_link_detail
remote_mustang_018_review_packet_device_link_detail=$remote_review_packet_device_link_detail
remote_mustang_018_review_packet_dp_altmode_detail=$remote_review_packet_dp_altmode_detail
remote_claim_plan_since_utc=$remote_claim_plan_since_utc
remote_claim_plan_expires_utc=$remote_claim_plan_expires_utc
claim_plan_now_utc=$NOW_UTC
claim_plan_expiry_status=$claim_plan_expiry_status
claim_plan_apply_policy=$CLAIM_PLAN_APPLY_POLICY
remote_claim_plan_evidence=$remote_claim_plan_evidence
remote_claim_plan_evidence_status=$remote_claim_plan_evidence_status
local_run_dir=$local_run_dir
local_packet_summary=$local_packet_summary
local_packet_summary_exists=$local_packet_summary_exists
local_d6_audit_log=$local_d6_log
local_d6_audit_log_exists=$local_d6_log_exists
local_d6_audit_gap_file=$local_d6_gap_file
local_d6_audit_gap_file_exists=$local_d6_gap_file_exists
local_d6_audit_gap_summary_file=$local_d6_gap_summary_file
local_d6_audit_gap_summary_file_exists=$local_d6_gap_summary_file_exists
local_candidate_scan_file=$local_candidate_scan_file
local_candidate_scan_file_exists=$local_candidate_scan_file_exists
freshness_gap_count=$freshness_gap_count
freshness_gaps=$freshness_gaps
EOF

if [ "$freshness_result" = CURRENT ]; then
    exit 0
fi

exit 3
