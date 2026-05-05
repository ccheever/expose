#!/bin/bash
# Expose OS - prepare a no-device P-MUSTANG 018 wake-up packet.
# @ref LLP 0134#p-mustang - Porcelain's attended 018 run needs an operator, board claims, and locks before any phone path.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/prepare-p-mustang-018-wakeup-packet.sh [options]

Creates a no-device handoff packet for the next attended P-MUSTANG 018 window:
current lane status, interpreted blocker summary, dry-run claim plan, and a
short operator handoff note. The script does not edit the fleet board, create
locks, run adb/fastboot, SSH, say, or touch a phone.

Options:
  --output-root DIR      Packet root directory.
                         Default: $EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets
  --since UTC           Claim-plan start timestamp.
  --expires UTC         Claim-plan expiration timestamp.
  --minutes N           Claim-plan duration when --expires is omitted.
                         Default: 45.
  --holder TEXT         Claim-plan holder. Default: Codex P-MUSTANG.
  --status-checker CMD  Status checker command. Default:
                         scripts/check-p-mustang-lane-status.sh
  --claim-plan CMD      Claim-plan command. Default:
                         scripts/print-p-mustang-018-claim-plan.sh
  --blocker-summary CMD Blocker summarizer command. Default:
                         scripts/summarize-p-mustang-018-blocker.sh
  --candidate-scan CMD  Retained Pixel evidence scanner command. Default:
                         scripts/scan-p-mustang-replication-candidates.sh
  -h, --help            Show this help.

Environment:
  P_MUSTANG_WAKEUP_PACKET_STAMP
                         Override packet timestamp for tests.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="${P_MUSTANG_WAKEUP_PACKET_STAMP:-$(date -u +%Y%m%dT%H%M%SZ)}"
CLAIM_PLAN_APPLY_POLICY=rerun_print_claim_plan_after_operator_returns
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets"
STATUS_CHECKER="$SCRIPT_DIR/check-p-mustang-lane-status.sh"
CLAIM_PLAN="$SCRIPT_DIR/print-p-mustang-018-claim-plan.sh"
BLOCKER_SUMMARY="$SCRIPT_DIR/summarize-p-mustang-018-blocker.sh"
CANDIDATE_SCAN="$SCRIPT_DIR/scan-p-mustang-replication-candidates.sh"
MINUTES=45
HOLDER="Codex P-MUSTANG"
SINCE=""
EXPIRES=""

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

write_d6_gap_summary() {
    local gaps_file="$1"
    local summary_file="$2"

    awk -v source_file="$gaps_file" '
        function yn(value) {
            return value ? "yes" : "no"
        }

        function add_unknown(key) {
            if (unknown == "") {
                unknown = key
            } else if (("," unknown ",") !~ ("," key ",")) {
                unknown = unknown "," key
            }
        }

        BEGIN {
            gap_count = 0
            missing_log = 0
            builtin_shell_display = 0
            usb_keyboard_input = 0
            rootfs_persistence = 0
            recovery_reproduction = 0
            evidence_paths = 0
            unknown = ""
        }

        /^d6_audit_log_missing=/ {
            missing_log = 1
        }

        $1 == "GAP" {
            gap_count += 1
            key = $2
            classified = 0

            if (key ~ /_evidence$/ || key == "manifest:display_text_evidence") {
                evidence_paths = 1
            }

            if (key ~ /^manifest:(expose_kernel_active|expose_pid1|no_stock_init|host_repeatable_boot|built_in_display_text|expose_kernel_evidence|expose_pid1_evidence|no_stock_init_evidence|host_repeatable_boot_evidence|display_text_evidence)$/) {
                builtin_shell_display = 1
                classified = 1
            }
            if (key == "usb_keyboard_candidate" || key ~ /^manifest:keyboard_shell_input/) {
                usb_keyboard_input = 1
                classified = 1
            }
            if (key ~ /^manifest:(rootfs_write_readback|reboot_persistence|power_cycle_persistence)/) {
                rootfs_persistence = 1
                classified = 1
            }
            if (key ~ /^manifest:(image_source_partition_recovery_doc|image_source_partition_recovery_evidence|non_operator_reproduction|evidence_control_transition)/) {
                recovery_reproduction = 1
                classified = 1
            }

            if (!classified) {
                add_unknown(key)
            }
        }

        END {
            if (missing_log) {
                result = "D6_AUDIT_LOG_MISSING"
                next_step = "inspect_d6_audit_log_path"
            } else if (gap_count > 0) {
                result = "BLOCKED_D6_INCOMPLETE"
                if (builtin_shell_display || usb_keyboard_input) {
                    next_step = "attended_018_module_bind_audit_before_rootfs_persistence"
                } else if (rootfs_persistence) {
                    next_step = "rootfs_readback_and_persistence_after_keyboard_positive"
                } else if (recovery_reproduction) {
                    next_step = "recovery_reproduction_and_evidence_control_after_d6_run"
                } else {
                    next_step = "review_remaining_d6_gaps"
                }
            } else {
                result = "NO_D6_GAP_LINES"
                next_step = "review_d6_audit_log"
            }

            print "d6_gap_summary_result=" result
            print "d6_gap_source_file=" source_file
            print "d6_gap_line_count=" gap_count
            print "d6_gap_bucket_builtin_shell_display=" yn(builtin_shell_display)
            print "d6_gap_bucket_usb_keyboard_input=" yn(usb_keyboard_input)
            print "d6_gap_bucket_rootfs_persistence=" yn(rootfs_persistence)
            print "d6_gap_bucket_recovery_reproduction=" yn(recovery_reproduction)
            print "d6_gap_bucket_evidence_paths=" yn(evidence_paths)
            print "d6_gap_unknown_keys=" (unknown == "" ? "none" : unknown)
            print "d6_gap_minimum_next_step=" next_step
        }
    ' "$gaps_file" >"$summary_file"
}

is_uint() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
        *) return 0 ;;
    esac
}

stamp_to_utc() {
    local stamp="$1"

    case "$stamp" in
        ????????T??????Z)
            printf '%s-%s-%sT%s:%s:%sZ\n' \
                "${stamp:0:4}" "${stamp:4:2}" "${stamp:6:2}" \
                "${stamp:9:2}" "${stamp:11:2}" "${stamp:13:2}"
            ;;
        *)
            return 1
            ;;
    esac
}

utc_epoch() {
    local timestamp="$1"
    local epoch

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

claim_expiry_status() {
    local now_utc="$1"
    local expires_utc="$2"
    local now_epoch
    local expires_epoch

    if [ -z "$expires_utc" ] || [ "$expires_utc" = missing ]; then
        printf 'missing\n'
        return
    fi
    if ! now_epoch="$(utc_epoch "$now_utc")"; then
        printf 'now_unparseable\n'
        return
    fi
    if ! expires_epoch="$(utc_epoch "$expires_utc")"; then
        printf 'expires_unparseable\n'
        return
    fi
    if [ "$now_epoch" -lt "$expires_epoch" ]; then
        printf 'active\n'
    else
        printf 'expired\n'
    fi
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --output-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --output-root requires a value." >&2; exit 2; }
            OUTPUT_ROOT="$2"
            shift 2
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
        --status-checker)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-checker requires a value." >&2; exit 2; }
            STATUS_CHECKER="$2"
            shift 2
            ;;
        --claim-plan)
            [ "$#" -ge 2 ] || { echo "ERROR: --claim-plan requires a value." >&2; exit 2; }
            CLAIM_PLAN="$2"
            shift 2
            ;;
        --blocker-summary)
            [ "$#" -ge 2 ] || { echo "ERROR: --blocker-summary requires a value." >&2; exit 2; }
            BLOCKER_SUMMARY="$2"
            shift 2
            ;;
        --candidate-scan)
            [ "$#" -ge 2 ] || { echo "ERROR: --candidate-scan requires a value." >&2; exit 2; }
            CANDIDATE_SCAN="$2"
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

if ! is_uint "$MINUTES" || [ "$MINUTES" -le 0 ]; then
    echo "ERROR: --minutes must be a positive integer." >&2
    exit 2
fi

[ -x "$STATUS_CHECKER" ] || { echo "ERROR: status checker is not executable: $STATUS_CHECKER" >&2; exit 2; }
[ -x "$CLAIM_PLAN" ] || { echo "ERROR: claim-plan command is not executable: $CLAIM_PLAN" >&2; exit 2; }
[ -x "$BLOCKER_SUMMARY" ] || { echo "ERROR: blocker summarizer is not executable: $BLOCKER_SUMMARY" >&2; exit 2; }

RUN_DIR="$OUTPUT_ROOT/$STAMP"
STATUS_FILE="$RUN_DIR/status.txt"
STATUS_STDOUT="$RUN_DIR/status-stdout.txt"
STATUS_STDERR="$RUN_DIR/status-stderr.txt"
BLOCKER_FILE="$RUN_DIR/blocker-summary.txt"
BLOCKER_STDERR="$RUN_DIR/blocker-summary-stderr.txt"
CLAIM_PLAN_FILE="$RUN_DIR/claim-plan.txt"
CLAIM_PLAN_STDERR="$RUN_DIR/claim-plan-stderr.txt"
CANDIDATE_SCAN_FILE="$RUN_DIR/retained-candidate-scan.txt"
CANDIDATE_SCAN_STDERR="$RUN_DIR/retained-candidate-scan-stderr.txt"
HANDOFF_FILE="$RUN_DIR/operator-handoff.md"
SUMMARY_FILE="$RUN_DIR/summary.txt"
D6_GAPS_FILE="$RUN_DIR/d6-audit-gaps.txt"
D6_GAP_SUMMARY_FILE="$RUN_DIR/d6-audit-gap-summary.txt"

mkdir -p "$RUN_DIR"
ln -sfn "$STAMP" "$OUTPUT_ROOT/latest"

status_rc=0
set +e
"$STATUS_CHECKER" --status-file "$STATUS_FILE" >"$STATUS_STDOUT" 2>"$STATUS_STDERR"
status_rc=$?
set -e

if [ ! -f "$STATUS_FILE" ]; then
    {
        echo "packet_result=ERROR_STATUS_FILE_MISSING"
        echo "phone_run_authorized=no"
        echo "run_dir=$RUN_DIR"
        echo "status_exit_code=$status_rc"
        echo "status_file=$STATUS_FILE"
        echo "status_stdout=$STATUS_STDOUT"
        echo "status_stderr=$STATUS_STDERR"
    } >"$SUMMARY_FILE"
    cat "$SUMMARY_FILE"
    exit 1
fi

blocker_rc=0
set +e
"$BLOCKER_SUMMARY" "$STATUS_FILE" >"$BLOCKER_FILE" 2>"$BLOCKER_STDERR"
blocker_rc=$?
set -e

claim_args=(--holder "$HOLDER" --minutes "$MINUTES")
[ -z "$SINCE" ] || claim_args+=(--since "$SINCE")
[ -z "$EXPIRES" ] || claim_args+=(--expires "$EXPIRES")

claim_rc=0
set +e
"$CLAIM_PLAN" "${claim_args[@]}" >"$CLAIM_PLAN_FILE" 2>"$CLAIM_PLAN_STDERR"
claim_rc=$?
set -e

candidate_scan_rc=missing
if [ -x "$CANDIDATE_SCAN" ]; then
    set +e
    "$CANDIDATE_SCAN" >"$CANDIDATE_SCAN_FILE" 2>"$CANDIDATE_SCAN_STDERR"
    candidate_scan_rc=$?
    set -e
else
    {
        echo "scan_result=CANDIDATE_SCAN_COMMAND_MISSING"
        echo "scanned=0"
        echo "ready=0"
        echo "malformed=1"
    } >"$CANDIDATE_SCAN_FILE"
    echo "ERROR: candidate scanner missing or not executable: $CANDIDATE_SCAN" >"$CANDIDATE_SCAN_STDERR"
fi

lane_status="$(value_or_missing lane_status "$STATUS_FILE")"
next_action="$(value_or_missing next_p_mustang_action "$STATUS_FILE")"
mustang_018_result="$(value_or_missing mustang_018_result "$STATUS_FILE")"
mustang_018_gate_gap_count="$(value_or_missing mustang_018_gate_gap_count "$STATUS_FILE")"
preflight_status="$(value_or_missing mustang_018_attended_preflight_status "$STATUS_FILE")"
preflight_gap_count="$(value_or_missing mustang_018_attended_preflight_gap_count "$STATUS_FILE")"
preflight_gaps="$(value_or_missing mustang_018_attended_preflight_gaps "$STATUS_FILE")"
wakeup_packet_command="$(value_or_missing mustang_018_wakeup_packet_command "$STATUS_FILE")"
build_machine_wakeup_packet_command="$(value_or_missing mustang_018_build_machine_wakeup_packet_command "$STATUS_FILE")"
build_machine_wakeup_freshness_result="$(value_or_missing mustang_018_build_machine_wakeup_freshness_result "$STATUS_FILE")"
build_machine_wakeup_freshness_gaps="$(value_or_missing mustang_018_build_machine_wakeup_freshness_gaps "$STATUS_FILE")"
build_machine_wakeup_expected_rootfs_source_ref="$(value_or_missing mustang_018_build_machine_wakeup_expected_rootfs_source_ref "$STATUS_FILE")"
build_machine_wakeup_expected_rootfs_doc_path="$(value_or_missing mustang_018_build_machine_wakeup_expected_rootfs_doc_path "$STATUS_FILE")"
build_machine_wakeup_rootfs_source_match="$(value_or_missing mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "$STATUS_FILE")"
build_machine_wakeup_rootfs_doc_match="$(value_or_missing mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "$STATUS_FILE")"
source_ref="$(value_or_missing mustang_018_source_ref "$STATUS_FILE")"
source_ref_status="$(value_or_missing mustang_018_source_ref_status "$STATUS_FILE")"
summary_source_ref="$(value_or_missing mustang_018_summary_source_ref "$STATUS_FILE")"
green_018_summary="$(value_or_missing green_module_bind_audit_018_summary "$STATUS_FILE")"
green_018_summary_source="$(value_or_missing green_module_bind_audit_018_summary_source "$STATUS_FILE")"
green_018_latest_summary="$(value_or_missing green_module_bind_audit_018_latest_summary "$STATUS_FILE")"
green_018_latest_result="$(value_or_missing green_module_bind_audit_018_latest_result "$STATUS_FILE")"
green_018_latest_gate_gap_count="$(value_or_missing green_module_bind_audit_018_latest_gate_gap_count "$STATUS_FILE")"
green_018_latest_age_seconds="$(value_or_missing green_module_bind_audit_018_latest_age_seconds "$STATUS_FILE")"
green_018_latest_stale="$(value_or_missing green_module_bind_audit_018_latest_stale "$STATUS_FILE")"
green_018_latest_stale_threshold_seconds="$(value_or_missing green_module_bind_audit_018_latest_stale_threshold_seconds "$STATUS_FILE")"
green_018_latest_review_present="$(value_or_missing green_module_bind_audit_018_latest_review_present "$STATUS_FILE")"
green_018_latest_probe_init_boot_expected_sha256="$(value_or_missing green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$STATUS_FILE")"
green_018_latest_probe_init_boot_actual_sha256="$(value_or_missing green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 "$STATUS_FILE")"
green_018_latest_artifact_sha256s_expected_sha256="$(value_or_missing green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 "$STATUS_FILE")"
green_018_latest_artifact_sha256s_actual_sha256="$(value_or_missing green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 "$STATUS_FILE")"
green_018_review_current="$(value_or_missing green_module_bind_audit_018_review_current "$STATUS_FILE")"
green_018_review_freshness_result="$(value_or_missing green_module_bind_audit_018_review_freshness_result "$STATUS_FILE")"
green_018_review_result="$(value_or_missing green_module_bind_audit_018_review_result "$STATUS_FILE")"
green_018_review_verdict="$(value_or_missing green_module_bind_audit_018_review_verdict "$STATUS_FILE")"
green_018_review_gap_count="$(value_or_missing green_module_bind_audit_018_review_gap_count "$STATUS_FILE")"
green_018_review_next_result="$(value_or_missing green_module_bind_audit_018_review_next_result "$STATUS_FILE")"
green_018_review_next_candidate="$(value_or_missing green_module_bind_audit_018_review_next_candidate "$STATUS_FILE")"
green_018_review_phone_run_authorized="$(value_or_missing green_module_bind_audit_018_review_phone_run_authorized "$STATUS_FILE")"
green_018_review_waiting_supplier_active="$(value_or_missing green_module_bind_audit_018_review_waiting_supplier_active "$STATUS_FILE")"
green_018_review_role_switch_waiting_supplier_values="$(value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$STATUS_FILE")"
green_018_review_role_switch_waiting_supplier_active="$(value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$STATUS_FILE")"
green_018_review_role_switch_device_links="$(value_or_missing green_module_bind_audit_018_review_role_switch_device_links "$STATUS_FILE")"
green_018_review_deferred_probe_listed="$(value_or_missing green_module_bind_audit_018_review_deferred_probe_listed "$STATUS_FILE")"
green_018_review_discriminator_summary="$(value_or_missing green_module_bind_audit_018_review_discriminator_summary "$STATUS_FILE")"
green_018_review_deferred_probe_detail="$(value_or_missing green_module_bind_audit_018_review_deferred_probe_detail "$STATUS_FILE")"
green_018_review_deferred_probe_chain_hint="$(value_or_missing green_module_bind_audit_018_review_deferred_probe_chain_hint "$STATUS_FILE")"
green_018_review_deferred_probe_chain_hint_status="$(value_or_missing green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$STATUS_FILE")"
green_018_review_waiting_supplier_paths_detail="$(value_or_missing green_module_bind_audit_018_review_waiting_supplier_paths_detail "$STATUS_FILE")"
green_018_review_waiting_supplier_active_detail="$(value_or_missing green_module_bind_audit_018_review_waiting_supplier_active_detail "$STATUS_FILE")"
green_018_review_role_switch_waiting_supplier_detail="$(value_or_missing green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$STATUS_FILE")"
green_018_review_role_switch_device_link_detail="$(value_or_missing green_module_bind_audit_018_review_role_switch_device_link_detail "$STATUS_FILE")"
green_018_review_device_link_detail="$(value_or_missing green_module_bind_audit_018_review_device_link_detail "$STATUS_FILE")"
green_018_review_dp_altmode_detail="$(value_or_missing green_module_bind_audit_018_review_dp_altmode_detail "$STATUS_FILE")"
d6_audit_result="$(value_or_missing d6_audit_result "$STATUS_FILE")"
d6_rootfs_bundle="$(value_or_missing d6_rootfs_bundle "$STATUS_FILE")"
d6_rootfs_expected_source_ref="$(value_or_missing d6_rootfs_expected_source_ref "$STATUS_FILE")"
d6_rootfs_expected_doc_path="$(value_or_missing d6_rootfs_expected_doc_path "$STATUS_FILE")"
d6_audit_source_ref="$(value_or_missing d6_audit_source_ref "$STATUS_FILE")"
d6_audit_source_ref_status="$(value_or_missing d6_audit_source_ref_status "$STATUS_FILE")"
d6_audit_pass_count="$(value_or_missing d6_audit_pass_count "$STATUS_FILE")"
d6_audit_gap_count="$(value_or_missing d6_audit_gap_count "$STATUS_FILE")"
d6_audit_gap_keys="$(value_or_missing d6_audit_gap_keys "$STATUS_FILE")"
d6_audit_minimum_next_step="$(value_or_missing d6_audit_minimum_next_step "$STATUS_FILE")"
d6_objective="$(value_or_missing d6_objective "$STATUS_FILE")"
d6_required_deliverables="$(value_or_missing d6_required_deliverables "$STATUS_FILE")"
d6_required_evidence_paths="$(value_or_missing d6_required_evidence_paths "$STATUS_FILE")"
d6_completion_missing_requirements="$(value_or_missing d6_completion_missing_requirements "$STATUS_FILE")"
d6_completion_audit_status="$(value_or_missing d6_completion_audit_status "$STATUS_FILE")"
d6_prompt_to_artifact_checklist_items="$(value_or_missing d6_prompt_to_artifact_checklist_items "$STATUS_FILE")"
d6_checklist_lane_identity_status="$(value_or_missing d6_checklist_lane_identity_status "$STATUS_FILE")"
d6_checklist_expose_kernel_active_status="$(value_or_missing d6_checklist_expose_kernel_active_status "$STATUS_FILE")"
d6_checklist_expose_pid1_status="$(value_or_missing d6_checklist_expose_pid1_status "$STATUS_FILE")"
d6_checklist_no_stock_init_status="$(value_or_missing d6_checklist_no_stock_init_status "$STATUS_FILE")"
d6_checklist_host_repeatable_boot_status="$(value_or_missing d6_checklist_host_repeatable_boot_status "$STATUS_FILE")"
d6_checklist_built_in_display_text_status="$(value_or_missing d6_checklist_built_in_display_text_status "$STATUS_FILE")"
d6_checklist_keyboard_shell_input_status="$(value_or_missing d6_checklist_keyboard_shell_input_status "$STATUS_FILE")"
d6_checklist_rootfs_bundle_review_status="$(value_or_missing d6_checklist_rootfs_bundle_review_status "$STATUS_FILE")"
d6_checklist_rootfs_write_readback_status="$(value_or_missing d6_checklist_rootfs_write_readback_status "$STATUS_FILE")"
d6_checklist_reboot_persistence_status="$(value_or_missing d6_checklist_reboot_persistence_status "$STATUS_FILE")"
d6_checklist_power_cycle_persistence_status="$(value_or_missing d6_checklist_power_cycle_persistence_status "$STATUS_FILE")"
d6_checklist_image_source_partition_recovery_doc_status="$(value_or_missing d6_checklist_image_source_partition_recovery_doc_status "$STATUS_FILE")"
d6_checklist_non_operator_reproduction_status="$(value_or_missing d6_checklist_non_operator_reproduction_status "$STATUS_FILE")"
d6_checklist_evidence_control_transition_status="$(value_or_missing d6_checklist_evidence_control_transition_status "$STATUS_FILE")"
d6_audit_log="$(value_or_missing d6_audit_log "$STATUS_FILE")"
d6_audit_gap_file="$D6_GAPS_FILE"
d6_audit_gap_summary_file="$D6_GAP_SUMMARY_FILE"
blocker_result="$(value_or_missing summary_result "$BLOCKER_FILE")"
operator_blocker="$(value_or_missing operator_blocker "$BLOCKER_FILE")"
gate_blocker="$(value_or_missing gate_blocker "$BLOCKER_FILE")"
board_claim_blockers="$(value_or_missing board_claim_blockers "$BLOCKER_FILE")"
lock_blockers="$(value_or_missing lock_blockers "$BLOCKER_FILE")"
board_claim_blocker_expiries="$(value_or_missing board_claim_blocker_expiries "$BLOCKER_FILE")"
lock_blocker_expiries="$(value_or_missing lock_blocker_expiries "$BLOCKER_FILE")"
board_claim_blocker_expired_resources="$(value_or_missing board_claim_blocker_expired_resources "$BLOCKER_FILE")"
board_claim_blocker_missing_expiry_resources="$(value_or_missing board_claim_blocker_missing_expiry_resources "$BLOCKER_FILE")"
lock_blocker_expired_resources="$(value_or_missing lock_blocker_expired_resources "$BLOCKER_FILE")"
lock_blocker_missing_expiry_resources="$(value_or_missing lock_blocker_missing_expiry_resources "$BLOCKER_FILE")"
blocking_claims_release_after_utc="$(value_or_missing blocking_claims_release_after_utc "$BLOCKER_FILE")"
other_lane_claim_holders="$(value_or_missing other_lane_claim_holders "$BLOCKER_FILE")"
source_ref_blocker="$(value_or_missing source_ref_blocker "$BLOCKER_FILE")"
source_ref_blockers="$(value_or_missing source_ref_blockers "$BLOCKER_FILE")"
blocker_count="$(value_or_missing blocker_count "$BLOCKER_FILE")"
blocker_reason="$(value_or_missing blocker_reason "$BLOCKER_FILE")"
safe_unattended_action="$(value_or_missing safe_unattended_action "$BLOCKER_FILE")"
attended_preflight_effective_authority="$(value_or_missing attended_preflight_effective_authority "$BLOCKER_FILE")"
attended_preflight_effective_status="$(value_or_missing attended_preflight_effective_status "$BLOCKER_FILE")"
attended_preflight_effective_gap_count="$(value_or_missing attended_preflight_effective_gap_count "$BLOCKER_FILE")"
attended_preflight_effective_gaps="$(value_or_missing attended_preflight_effective_gaps "$BLOCKER_FILE")"
green_lane_status="$(value_or_missing green_lane_status "$BLOCKER_FILE")"
green_next_operator_action="$(value_or_missing green_next_operator_action "$BLOCKER_FILE")"
green_supervisor_final_result="$(value_or_missing green_supervisor_final_result "$BLOCKER_FILE")"
green_supervisor_action_result="$(value_or_missing green_supervisor_action_result "$BLOCKER_FILE")"
green_supervisor_progress_stale="$(value_or_missing green_supervisor_progress_stale "$BLOCKER_FILE")"
remote_green_018_latest_result="$(value_or_missing remote_green_module_bind_audit_018_latest_result "$BLOCKER_FILE")"
remote_green_018_latest_stale="$(value_or_missing remote_green_module_bind_audit_018_latest_stale "$BLOCKER_FILE")"
remote_green_018_review_freshness_result="$(value_or_missing remote_green_module_bind_audit_018_review_freshness_result "$BLOCKER_FILE")"
remote_green_018_review_next_result="$(value_or_missing remote_green_module_bind_audit_018_review_next_result "$BLOCKER_FILE")"
remote_green_018_review_next_candidate="$(value_or_missing remote_green_module_bind_audit_018_review_next_candidate "$BLOCKER_FILE")"
remote_green_018_review_phone_run_authorized="$(value_or_missing remote_green_module_bind_audit_018_review_phone_run_authorized "$BLOCKER_FILE")"
remote_green_018_review_waiting_supplier_active="$(value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_active "$BLOCKER_FILE")"
remote_green_018_review_role_switch_waiting_supplier_values="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$BLOCKER_FILE")"
remote_green_018_review_role_switch_waiting_supplier_active="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$BLOCKER_FILE")"
remote_green_018_review_role_switch_device_links="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_device_links "$BLOCKER_FILE")"
remote_green_018_review_deferred_probe_listed="$(value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_listed "$BLOCKER_FILE")"
remote_green_018_review_discriminator_summary="$(value_or_missing remote_green_module_bind_audit_018_review_discriminator_summary "$BLOCKER_FILE")"
remote_green_018_review_deferred_probe_detail="$(value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_detail "$BLOCKER_FILE")"
remote_green_018_review_deferred_probe_chain_hint="$(value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$BLOCKER_FILE")"
remote_green_018_review_deferred_probe_chain_hint_status="$(value_or_missing remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$BLOCKER_FILE")"
remote_green_018_review_waiting_supplier_paths_detail="$(value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$BLOCKER_FILE")"
remote_green_018_review_waiting_supplier_active_detail="$(value_or_missing remote_green_module_bind_audit_018_review_waiting_supplier_active_detail "$BLOCKER_FILE")"
remote_green_018_review_role_switch_waiting_supplier_detail="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$BLOCKER_FILE")"
remote_green_018_review_role_switch_device_link_detail="$(value_or_missing remote_green_module_bind_audit_018_review_role_switch_device_link_detail "$BLOCKER_FILE")"
remote_green_018_review_device_link_detail="$(value_or_missing remote_green_module_bind_audit_018_review_device_link_detail "$BLOCKER_FILE")"
remote_green_018_review_dp_altmode_detail="$(value_or_missing remote_green_module_bind_audit_018_review_dp_altmode_detail "$BLOCKER_FILE")"
green_018_review_effective_authority="$(value_or_missing green_module_bind_audit_018_review_effective_authority "$BLOCKER_FILE")"
green_018_review_effective_freshness_result="$(value_or_missing green_module_bind_audit_018_review_effective_freshness_result "$BLOCKER_FILE")"
green_018_review_effective_next_result="$(value_or_missing green_module_bind_audit_018_review_effective_next_result "$BLOCKER_FILE")"
green_018_review_effective_next_candidate="$(value_or_missing green_module_bind_audit_018_review_effective_next_candidate "$BLOCKER_FILE")"
green_018_review_effective_phone_run_authorized="$(value_or_missing green_module_bind_audit_018_review_effective_phone_run_authorized "$BLOCKER_FILE")"
green_018_review_effective_waiting_supplier_active="$(value_or_missing green_module_bind_audit_018_review_effective_waiting_supplier_active "$BLOCKER_FILE")"
green_018_review_effective_role_switch_waiting_supplier_values="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values "$BLOCKER_FILE")"
green_018_review_effective_role_switch_waiting_supplier_active="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active "$BLOCKER_FILE")"
green_018_review_effective_role_switch_device_links="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_device_links "$BLOCKER_FILE")"
green_018_review_effective_deferred_probe_listed="$(value_or_missing green_module_bind_audit_018_review_effective_deferred_probe_listed "$BLOCKER_FILE")"
green_018_review_effective_discriminator_summary="$(value_or_missing green_module_bind_audit_018_review_effective_discriminator_summary "$BLOCKER_FILE")"
green_018_review_effective_deferred_probe_detail="$(value_or_missing green_module_bind_audit_018_review_effective_deferred_probe_detail "$BLOCKER_FILE")"
green_018_review_effective_deferred_probe_chain_hint="$(value_or_missing green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$BLOCKER_FILE")"
green_018_review_effective_deferred_probe_chain_hint_status="$(value_or_missing green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$BLOCKER_FILE")"
green_018_review_effective_waiting_supplier_paths_detail="$(value_or_missing green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail "$BLOCKER_FILE")"
green_018_review_effective_waiting_supplier_active_detail="$(value_or_missing green_module_bind_audit_018_review_effective_waiting_supplier_active_detail "$BLOCKER_FILE")"
green_018_review_effective_role_switch_waiting_supplier_detail="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail "$BLOCKER_FILE")"
green_018_review_effective_role_switch_device_link_detail="$(value_or_missing green_module_bind_audit_018_review_effective_role_switch_device_link_detail "$BLOCKER_FILE")"
green_018_review_effective_device_link_detail="$(value_or_missing green_module_bind_audit_018_review_effective_device_link_detail "$BLOCKER_FILE")"
green_018_review_effective_dp_altmode_detail="$(value_or_missing green_module_bind_audit_018_review_effective_dp_altmode_detail "$BLOCKER_FILE")"
review_packet_role_switch_waiting_supplier_values="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_values "$BLOCKER_FILE")"
review_packet_role_switch_waiting_supplier_active="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_active "$BLOCKER_FILE")"
review_packet_role_switch_device_links="$(value_or_missing mustang_018_review_packet_role_switch_device_links "$BLOCKER_FILE")"
review_packet_effective_role_switch_authority="$(value_or_missing mustang_018_review_packet_effective_role_switch_authority "$BLOCKER_FILE")"
review_packet_effective_role_switch_waiting_supplier_values="$(value_or_missing mustang_018_review_packet_effective_role_switch_waiting_supplier_values "$BLOCKER_FILE")"
review_packet_effective_role_switch_waiting_supplier_active="$(value_or_missing mustang_018_review_packet_effective_role_switch_waiting_supplier_active "$BLOCKER_FILE")"
review_packet_effective_role_switch_device_links="$(value_or_missing mustang_018_review_packet_effective_role_switch_device_links "$BLOCKER_FILE")"
review_packet_deferred_probe_detail="$(value_or_missing mustang_018_review_packet_deferred_probe_detail "$BLOCKER_FILE")"
review_packet_deferred_probe_chain_hint="$(value_or_missing mustang_018_review_packet_deferred_probe_chain_hint "$BLOCKER_FILE")"
review_packet_deferred_probe_chain_hint_status="$(value_or_missing mustang_018_review_packet_deferred_probe_chain_hint_status "$BLOCKER_FILE")"
review_packet_waiting_supplier_paths_detail="$(value_or_missing mustang_018_review_packet_waiting_supplier_paths_detail "$BLOCKER_FILE")"
review_packet_waiting_supplier_active_detail="$(value_or_missing mustang_018_review_packet_waiting_supplier_active_detail "$BLOCKER_FILE")"
review_packet_role_switch_waiting_supplier_detail="$(value_or_missing mustang_018_review_packet_role_switch_waiting_supplier_detail "$BLOCKER_FILE")"
review_packet_role_switch_device_link_detail="$(value_or_missing mustang_018_review_packet_role_switch_device_link_detail "$BLOCKER_FILE")"
review_packet_device_link_detail="$(value_or_missing mustang_018_review_packet_device_link_detail "$BLOCKER_FILE")"
review_packet_dp_altmode_detail="$(value_or_missing mustang_018_review_packet_dp_altmode_detail "$BLOCKER_FILE")"
claim_source_ref="$(value_or_missing source_ref "$CLAIM_PLAN_FILE")"
claim_source_ref_status="$(value_or_missing source_ref_status "$CLAIM_PLAN_FILE")"
claim_evidence="$(value_or_missing evidence "$CLAIM_PLAN_FILE")"
claim_evidence_status="$(value_or_missing evidence_status "$CLAIM_PLAN_FILE")"
claim_since="$(value_or_missing since_utc "$CLAIM_PLAN_FILE")"
claim_expires="$(value_or_missing expires_utc "$CLAIM_PLAN_FILE")"
claim_now="$(stamp_to_utc "$STAMP" 2>/dev/null || date -u +%Y-%m-%dT%H:%M:%SZ)"
claim_expiry="$(claim_expiry_status "$claim_now" "$claim_expires")"
claim_required_board="$(value_or_missing required_board_resources "$CLAIM_PLAN_FILE")"
claim_required_locks="$(value_or_missing required_lock_resources "$CLAIM_PLAN_FILE")"
claim_preflight_command="$(value_or_missing preflight_command "$CLAIM_PLAN_FILE")"
claim_execute_command="$(value_or_missing execute_command "$CLAIM_PLAN_FILE")"
candidate_scan_result="$(value_or_missing scan_result "$CANDIDATE_SCAN_FILE")"
candidate_scan_scanned="$(value_or_missing scanned "$CANDIDATE_SCAN_FILE")"
candidate_scan_ready="$(value_or_missing ready "$CANDIDATE_SCAN_FILE")"
candidate_scan_malformed="$(value_or_missing malformed "$CANDIDATE_SCAN_FILE")"
if [ "$candidate_scan_result" = missing ] && [ "$candidate_scan_rc" != missing ]; then
    candidate_scan_result=ERROR_CANDIDATE_SCAN_FAILED
fi

if [ "$blocker_result" = READY_FOR_ATTENDED_EXECUTE ] && [ "$status_rc" -eq 0 ]; then
    packet_result=READY_FOR_OPERATOR_CONFIRMATION_AND_ATTENDED_LAUNCHER
else
    packet_result=BLOCKED_OPERATOR_OR_CLAIMS
fi

if [ -f "$d6_audit_log" ]; then
    awk '$1 == "GAP" { print }' "$d6_audit_log" >"$D6_GAPS_FILE"
    if [ ! -s "$D6_GAPS_FILE" ]; then
        echo "no_gap_lines_found_in=$d6_audit_log" >"$D6_GAPS_FILE"
    fi
else
    echo "d6_audit_log_missing=$d6_audit_log" >"$D6_GAPS_FILE"
fi
write_d6_gap_summary "$D6_GAPS_FILE" "$D6_GAP_SUMMARY_FILE"

d6_gap_summary_result="$(value_or_missing d6_gap_summary_result "$D6_GAP_SUMMARY_FILE")"
d6_gap_line_count="$(value_or_missing d6_gap_line_count "$D6_GAP_SUMMARY_FILE")"
d6_gap_bucket_builtin_shell_display="$(value_or_missing d6_gap_bucket_builtin_shell_display "$D6_GAP_SUMMARY_FILE")"
d6_gap_bucket_usb_keyboard_input="$(value_or_missing d6_gap_bucket_usb_keyboard_input "$D6_GAP_SUMMARY_FILE")"
d6_gap_bucket_rootfs_persistence="$(value_or_missing d6_gap_bucket_rootfs_persistence "$D6_GAP_SUMMARY_FILE")"
d6_gap_bucket_recovery_reproduction="$(value_or_missing d6_gap_bucket_recovery_reproduction "$D6_GAP_SUMMARY_FILE")"
d6_gap_bucket_evidence_paths="$(value_or_missing d6_gap_bucket_evidence_paths "$D6_GAP_SUMMARY_FILE")"
d6_gap_unknown_keys="$(value_or_missing d6_gap_unknown_keys "$D6_GAP_SUMMARY_FILE")"
d6_gap_minimum_next_step="$(value_or_missing d6_gap_minimum_next_step "$D6_GAP_SUMMARY_FILE")"

{
    echo "packet_result=$packet_result"
    echo "phone_run_authorized=no"
    echo "touches_phone=no"
    echo "mutates_board=no"
    echo "mutates_locks=no"
    echo "timestamp_utc=$STAMP"
    echo "run_dir=$RUN_DIR"
    echo "repo_root=$REPO_ROOT"
    echo "status_exit_code=$status_rc"
    echo "blocker_exit_code=$blocker_rc"
    echo "claim_plan_exit_code=$claim_rc"
    echo "lane_status=$lane_status"
    echo "next_p_mustang_action=$next_action"
    echo "mustang_018_result=$mustang_018_result"
    echo "mustang_018_gate_gap_count=$mustang_018_gate_gap_count"
    echo "mustang_018_summary_source_ref=$summary_source_ref"
    echo "mustang_018_source_ref=$source_ref"
    echo "mustang_018_source_ref_status=$source_ref_status"
    echo "mustang_018_attended_preflight_status=$preflight_status"
    echo "mustang_018_attended_preflight_gap_count=$preflight_gap_count"
    echo "mustang_018_attended_preflight_gaps=$preflight_gaps"
    echo "mustang_018_wakeup_packet_command=$wakeup_packet_command"
    echo "mustang_018_build_machine_wakeup_packet_command=$build_machine_wakeup_packet_command"
    echo "mustang_018_build_machine_wakeup_freshness_result=$build_machine_wakeup_freshness_result"
    echo "mustang_018_build_machine_wakeup_freshness_gaps=$build_machine_wakeup_freshness_gaps"
    echo "mustang_018_build_machine_wakeup_expected_rootfs_source_ref=$build_machine_wakeup_expected_rootfs_source_ref"
    echo "mustang_018_build_machine_wakeup_expected_rootfs_doc_path=$build_machine_wakeup_expected_rootfs_doc_path"
    echo "mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches=$build_machine_wakeup_rootfs_source_match"
    echo "mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches=$build_machine_wakeup_rootfs_doc_match"
    echo "green_module_bind_audit_018_summary=$green_018_summary"
    echo "green_module_bind_audit_018_summary_source=$green_018_summary_source"
    echo "green_module_bind_audit_018_latest_summary=$green_018_latest_summary"
    echo "green_module_bind_audit_018_latest_result=$green_018_latest_result"
    echo "green_module_bind_audit_018_latest_gate_gap_count=$green_018_latest_gate_gap_count"
    echo "green_module_bind_audit_018_latest_age_seconds=$green_018_latest_age_seconds"
    echo "green_module_bind_audit_018_latest_stale=$green_018_latest_stale"
    echo "green_module_bind_audit_018_latest_stale_threshold_seconds=$green_018_latest_stale_threshold_seconds"
    echo "green_module_bind_audit_018_latest_review_present=$green_018_latest_review_present"
    echo "green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=$green_018_latest_probe_init_boot_expected_sha256"
    echo "green_module_bind_audit_018_latest_probe_init_boot_actual_sha256=$green_018_latest_probe_init_boot_actual_sha256"
    echo "green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=$green_018_latest_artifact_sha256s_expected_sha256"
    echo "green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256=$green_018_latest_artifact_sha256s_actual_sha256"
    echo "green_module_bind_audit_018_review_current=$green_018_review_current"
    echo "green_module_bind_audit_018_review_freshness_result=$green_018_review_freshness_result"
    echo "green_module_bind_audit_018_review_result=$green_018_review_result"
    echo "green_module_bind_audit_018_review_verdict=$green_018_review_verdict"
    echo "green_module_bind_audit_018_review_gap_count=$green_018_review_gap_count"
    echo "green_module_bind_audit_018_review_next_result=$green_018_review_next_result"
    echo "green_module_bind_audit_018_review_next_candidate=$green_018_review_next_candidate"
    echo "green_module_bind_audit_018_review_phone_run_authorized=$green_018_review_phone_run_authorized"
    echo "green_module_bind_audit_018_review_waiting_supplier_active=$green_018_review_waiting_supplier_active"
    echo "green_module_bind_audit_018_review_role_switch_waiting_supplier_values=$green_018_review_role_switch_waiting_supplier_values"
    echo "green_module_bind_audit_018_review_role_switch_waiting_supplier_active=$green_018_review_role_switch_waiting_supplier_active"
    echo "green_module_bind_audit_018_review_role_switch_device_links=$green_018_review_role_switch_device_links"
    echo "green_module_bind_audit_018_review_deferred_probe_listed=$green_018_review_deferred_probe_listed"
    echo "green_module_bind_audit_018_review_discriminator_summary=$green_018_review_discriminator_summary"
    echo "green_module_bind_audit_018_review_deferred_probe_detail=$green_018_review_deferred_probe_detail"
    echo "green_module_bind_audit_018_review_deferred_probe_chain_hint=$green_018_review_deferred_probe_chain_hint"
    echo "green_module_bind_audit_018_review_deferred_probe_chain_hint_status=$green_018_review_deferred_probe_chain_hint_status"
    echo "green_module_bind_audit_018_review_waiting_supplier_paths_detail=$green_018_review_waiting_supplier_paths_detail"
    echo "green_module_bind_audit_018_review_waiting_supplier_active_detail=$green_018_review_waiting_supplier_active_detail"
    echo "green_module_bind_audit_018_review_role_switch_waiting_supplier_detail=$green_018_review_role_switch_waiting_supplier_detail"
    echo "green_module_bind_audit_018_review_role_switch_device_link_detail=$green_018_review_role_switch_device_link_detail"
    echo "green_module_bind_audit_018_review_device_link_detail=$green_018_review_device_link_detail"
    echo "green_module_bind_audit_018_review_dp_altmode_detail=$green_018_review_dp_altmode_detail"
    echo "green_module_bind_audit_018_review_effective_authority=$green_018_review_effective_authority"
    echo "green_module_bind_audit_018_review_effective_freshness_result=$green_018_review_effective_freshness_result"
    echo "green_module_bind_audit_018_review_effective_next_result=$green_018_review_effective_next_result"
    echo "green_module_bind_audit_018_review_effective_next_candidate=$green_018_review_effective_next_candidate"
    echo "green_module_bind_audit_018_review_effective_phone_run_authorized=$green_018_review_effective_phone_run_authorized"
    echo "green_module_bind_audit_018_review_effective_waiting_supplier_active=$green_018_review_effective_waiting_supplier_active"
    echo "green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values=$green_018_review_effective_role_switch_waiting_supplier_values"
    echo "green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active=$green_018_review_effective_role_switch_waiting_supplier_active"
    echo "green_module_bind_audit_018_review_effective_role_switch_device_links=$green_018_review_effective_role_switch_device_links"
    echo "green_module_bind_audit_018_review_effective_deferred_probe_listed=$green_018_review_effective_deferred_probe_listed"
    echo "green_module_bind_audit_018_review_effective_discriminator_summary=$green_018_review_effective_discriminator_summary"
    echo "green_module_bind_audit_018_review_effective_deferred_probe_detail=$green_018_review_effective_deferred_probe_detail"
    echo "green_module_bind_audit_018_review_effective_deferred_probe_chain_hint=$green_018_review_effective_deferred_probe_chain_hint"
    echo "green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status=$green_018_review_effective_deferred_probe_chain_hint_status"
    echo "green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail=$green_018_review_effective_waiting_supplier_paths_detail"
    echo "green_module_bind_audit_018_review_effective_waiting_supplier_active_detail=$green_018_review_effective_waiting_supplier_active_detail"
    echo "green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail=$green_018_review_effective_role_switch_waiting_supplier_detail"
    echo "green_module_bind_audit_018_review_effective_role_switch_device_link_detail=$green_018_review_effective_role_switch_device_link_detail"
    echo "green_module_bind_audit_018_review_effective_device_link_detail=$green_018_review_effective_device_link_detail"
    echo "green_module_bind_audit_018_review_effective_dp_altmode_detail=$green_018_review_effective_dp_altmode_detail"
    echo "blocker_summary_result=$blocker_result"
    echo "operator_blocker=$operator_blocker"
    echo "gate_blocker=$gate_blocker"
    echo "board_claim_blockers=$board_claim_blockers"
    echo "lock_blockers=$lock_blockers"
    echo "board_claim_blocker_expiries=$board_claim_blocker_expiries"
    echo "lock_blocker_expiries=$lock_blocker_expiries"
    echo "board_claim_blocker_expired_resources=$board_claim_blocker_expired_resources"
    echo "board_claim_blocker_missing_expiry_resources=$board_claim_blocker_missing_expiry_resources"
    echo "lock_blocker_expired_resources=$lock_blocker_expired_resources"
    echo "lock_blocker_missing_expiry_resources=$lock_blocker_missing_expiry_resources"
    echo "blocking_claims_release_after_utc=$blocking_claims_release_after_utc"
    echo "other_lane_claim_holders=$other_lane_claim_holders"
    echo "source_ref_blocker=$source_ref_blocker"
    echo "source_ref_blockers=$source_ref_blockers"
    echo "blocker_count=$blocker_count"
    echo "blocker_reason=$blocker_reason"
    echo "safe_unattended_action=$safe_unattended_action"
    echo "attended_preflight_effective_authority=$attended_preflight_effective_authority"
    echo "attended_preflight_effective_status=$attended_preflight_effective_status"
    echo "attended_preflight_effective_gap_count=$attended_preflight_effective_gap_count"
    echo "attended_preflight_effective_gaps=$attended_preflight_effective_gaps"
    echo "green_lane_status=$green_lane_status"
    echo "green_next_operator_action=$green_next_operator_action"
    echo "green_supervisor_final_result=$green_supervisor_final_result"
    echo "green_supervisor_action_result=$green_supervisor_action_result"
    echo "green_supervisor_progress_stale=$green_supervisor_progress_stale"
    echo "remote_green_module_bind_audit_018_latest_result=$remote_green_018_latest_result"
    echo "remote_green_module_bind_audit_018_latest_stale=$remote_green_018_latest_stale"
    echo "remote_green_module_bind_audit_018_review_freshness_result=$remote_green_018_review_freshness_result"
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
    echo "mustang_018_review_packet_role_switch_waiting_supplier_values=$review_packet_role_switch_waiting_supplier_values"
    echo "mustang_018_review_packet_role_switch_waiting_supplier_active=$review_packet_role_switch_waiting_supplier_active"
    echo "mustang_018_review_packet_role_switch_device_links=$review_packet_role_switch_device_links"
    echo "mustang_018_review_packet_effective_role_switch_authority=$review_packet_effective_role_switch_authority"
    echo "mustang_018_review_packet_effective_role_switch_waiting_supplier_values=$review_packet_effective_role_switch_waiting_supplier_values"
    echo "mustang_018_review_packet_effective_role_switch_waiting_supplier_active=$review_packet_effective_role_switch_waiting_supplier_active"
    echo "mustang_018_review_packet_effective_role_switch_device_links=$review_packet_effective_role_switch_device_links"
    echo "mustang_018_review_packet_deferred_probe_detail=$review_packet_deferred_probe_detail"
    echo "mustang_018_review_packet_deferred_probe_chain_hint=$review_packet_deferred_probe_chain_hint"
    echo "mustang_018_review_packet_deferred_probe_chain_hint_status=$review_packet_deferred_probe_chain_hint_status"
    echo "mustang_018_review_packet_waiting_supplier_paths_detail=$review_packet_waiting_supplier_paths_detail"
    echo "mustang_018_review_packet_waiting_supplier_active_detail=$review_packet_waiting_supplier_active_detail"
    echo "mustang_018_review_packet_role_switch_waiting_supplier_detail=$review_packet_role_switch_waiting_supplier_detail"
    echo "mustang_018_review_packet_role_switch_device_link_detail=$review_packet_role_switch_device_link_detail"
    echo "mustang_018_review_packet_device_link_detail=$review_packet_device_link_detail"
    echo "mustang_018_review_packet_dp_altmode_detail=$review_packet_dp_altmode_detail"
    echo "d6_audit_result=$d6_audit_result"
    echo "d6_rootfs_bundle=$d6_rootfs_bundle"
    echo "d6_rootfs_expected_source_ref=$d6_rootfs_expected_source_ref"
    echo "d6_rootfs_expected_doc_path=$d6_rootfs_expected_doc_path"
    echo "d6_audit_source_ref=$d6_audit_source_ref"
    echo "d6_audit_source_ref_status=$d6_audit_source_ref_status"
    echo "d6_audit_pass_count=$d6_audit_pass_count"
    echo "d6_audit_gap_count=$d6_audit_gap_count"
    echo "d6_audit_gap_keys=$d6_audit_gap_keys"
    echo "d6_audit_minimum_next_step=$d6_audit_minimum_next_step"
    echo "d6_objective=$d6_objective"
    echo "d6_required_deliverables=$d6_required_deliverables"
    echo "d6_required_evidence_paths=$d6_required_evidence_paths"
    echo "d6_completion_missing_requirements=$d6_completion_missing_requirements"
    echo "d6_completion_audit_status=$d6_completion_audit_status"
    echo "d6_prompt_to_artifact_checklist_items=$d6_prompt_to_artifact_checklist_items"
    echo "d6_checklist_lane_identity_status=$d6_checklist_lane_identity_status"
    echo "d6_checklist_expose_kernel_active_status=$d6_checklist_expose_kernel_active_status"
    echo "d6_checklist_expose_pid1_status=$d6_checklist_expose_pid1_status"
    echo "d6_checklist_no_stock_init_status=$d6_checklist_no_stock_init_status"
    echo "d6_checklist_host_repeatable_boot_status=$d6_checklist_host_repeatable_boot_status"
    echo "d6_checklist_built_in_display_text_status=$d6_checklist_built_in_display_text_status"
    echo "d6_checklist_keyboard_shell_input_status=$d6_checklist_keyboard_shell_input_status"
    echo "d6_checklist_rootfs_bundle_review_status=$d6_checklist_rootfs_bundle_review_status"
    echo "d6_checklist_rootfs_write_readback_status=$d6_checklist_rootfs_write_readback_status"
    echo "d6_checklist_reboot_persistence_status=$d6_checklist_reboot_persistence_status"
    echo "d6_checklist_power_cycle_persistence_status=$d6_checklist_power_cycle_persistence_status"
    echo "d6_checklist_image_source_partition_recovery_doc_status=$d6_checklist_image_source_partition_recovery_doc_status"
    echo "d6_checklist_non_operator_reproduction_status=$d6_checklist_non_operator_reproduction_status"
    echo "d6_checklist_evidence_control_transition_status=$d6_checklist_evidence_control_transition_status"
    echo "d6_audit_log=$d6_audit_log"
    echo "d6_audit_gap_file=$d6_audit_gap_file"
    echo "d6_audit_gap_summary_file=$d6_audit_gap_summary_file"
    echo "d6_gap_summary_result=$d6_gap_summary_result"
    echo "d6_gap_line_count=$d6_gap_line_count"
    echo "d6_gap_bucket_builtin_shell_display=$d6_gap_bucket_builtin_shell_display"
    echo "d6_gap_bucket_usb_keyboard_input=$d6_gap_bucket_usb_keyboard_input"
    echo "d6_gap_bucket_rootfs_persistence=$d6_gap_bucket_rootfs_persistence"
    echo "d6_gap_bucket_recovery_reproduction=$d6_gap_bucket_recovery_reproduction"
    echo "d6_gap_bucket_evidence_paths=$d6_gap_bucket_evidence_paths"
    echo "d6_gap_unknown_keys=$d6_gap_unknown_keys"
    echo "d6_gap_minimum_next_step=$d6_gap_minimum_next_step"
    echo "claim_plan_source_ref=$claim_source_ref"
    echo "claim_plan_source_ref_status=$claim_source_ref_status"
    echo "claim_plan_evidence=$claim_evidence"
    echo "claim_plan_evidence_status=$claim_evidence_status"
    echo "claim_plan_since_utc=$claim_since"
    echo "claim_plan_expires_utc=$claim_expires"
    echo "claim_plan_now_utc=$claim_now"
    echo "claim_plan_expiry_status=$claim_expiry"
    echo "claim_plan_apply_policy=$CLAIM_PLAN_APPLY_POLICY"
    echo "claim_plan_required_board_resources=$claim_required_board"
    echo "claim_plan_required_lock_resources=$claim_required_locks"
    echo "claim_plan_preflight_command=$claim_preflight_command"
    echo "claim_plan_execute_command=$claim_execute_command"
    echo "candidate_scan_exit_code=$candidate_scan_rc"
    echo "candidate_scan_result=$candidate_scan_result"
    echo "candidate_scan_scanned=$candidate_scan_scanned"
    echo "candidate_scan_ready=$candidate_scan_ready"
    echo "candidate_scan_malformed=$candidate_scan_malformed"
    echo "candidate_scan_file=$CANDIDATE_SCAN_FILE"
    echo "candidate_scan_stderr=$CANDIDATE_SCAN_STDERR"
    echo "status_file=$STATUS_FILE"
    echo "status_stdout=$STATUS_STDOUT"
    echo "status_stderr=$STATUS_STDERR"
    echo "blocker_summary_file=$BLOCKER_FILE"
    echo "blocker_summary_stderr=$BLOCKER_STDERR"
    echo "claim_plan_file=$CLAIM_PLAN_FILE"
    echo "claim_plan_stderr=$CLAIM_PLAN_STDERR"
    echo "operator_handoff_file=$HANDOFF_FILE"
    echo "summary_file=$SUMMARY_FILE"
} >"$SUMMARY_FILE"

cat >"$HANDOFF_FILE" <<EOF
# P-MUSTANG 018 Wake-Up Packet

Packet: \`$RUN_DIR\`
Result: \`$packet_result\`

No phone run is authorized by this packet. It is a no-device handoff artifact.

## Current Gate

- Lane status: \`$lane_status\`
- 018 dry-run result: \`$mustang_018_result\`
- 018 gate gaps: \`$mustang_018_gate_gap_count\`
- Attended preflight: \`$preflight_status\`
- Attended preflight gaps: \`$preflight_gap_count\`
- Effective attended preflight: \`$attended_preflight_effective_status\` / authority \`$attended_preflight_effective_authority\` / gaps \`$attended_preflight_effective_gap_count\`
- Wake-up packet command: \`$wakeup_packet_command\`
- Build-machine wake-up packet command: \`$build_machine_wakeup_packet_command\`
- Build-machine wake-up freshness: \`$build_machine_wakeup_freshness_result\`; gaps \`$build_machine_wakeup_freshness_gaps\`; rootfs source \`$build_machine_wakeup_expected_rootfs_source_ref\`, doc \`$build_machine_wakeup_expected_rootfs_doc_path\`; rootfs source match \`$build_machine_wakeup_rootfs_source_match\`, doc match \`$build_machine_wakeup_rootfs_doc_match\`
- Source ref: \`$source_ref\`
- Source-ref blocker: \`$source_ref_blocker\` (\`$source_ref_blockers\`)
- Blocker reason: \`$blocker_reason\`
- Safe unattended action: \`$safe_unattended_action\`
- Green 018 latest: \`$green_018_latest_result\`; age \`$green_018_latest_age_seconds\` seconds, stale \`$green_018_latest_stale\` at threshold \`$green_018_latest_stale_threshold_seconds\`, review present \`$green_018_latest_review_present\`, review current \`$green_018_review_current\`
- Green 018 review freshness: \`$green_018_review_freshness_result\`; next result \`$green_018_review_next_result\`, next candidate \`$green_018_review_next_candidate\`, phone authorized \`$green_018_review_phone_run_authorized\`; discriminator \`$green_018_review_discriminator_summary\`; role-switch supplier values \`$green_018_review_role_switch_waiting_supplier_values\`, active \`$green_018_review_role_switch_waiting_supplier_active\`, device links \`$green_018_review_role_switch_device_links\`
- Effective Green 018 review: \`$green_018_review_effective_freshness_result\`; next result \`$green_018_review_effective_next_result\`, next candidate \`$green_018_review_effective_next_candidate\`, phone authorized \`$green_018_review_effective_phone_run_authorized\`, discriminator \`$green_018_review_effective_discriminator_summary\`, via \`$green_018_review_effective_authority\`
- Effective Green 018 evidence details: deferred \`$green_018_review_effective_deferred_probe_detail\`; deferred chain hint \`$green_018_review_effective_deferred_probe_chain_hint\` / \`$green_018_review_effective_deferred_probe_chain_hint_status\`; waiting paths \`$green_018_review_effective_waiting_supplier_paths_detail\`; active suppliers \`$green_018_review_effective_waiting_supplier_active_detail\`; role switch \`$green_018_review_effective_role_switch_waiting_supplier_detail\`; role devices \`$green_018_review_effective_role_switch_device_link_detail\`; devlinks \`$green_018_review_effective_device_link_detail\`; DP altmode \`$green_018_review_effective_dp_altmode_detail\`
- P-MUSTANG 018 role-switch review: supplier values \`$review_packet_effective_role_switch_waiting_supplier_values\`, active \`$review_packet_effective_role_switch_waiting_supplier_active\`, device links \`$review_packet_effective_role_switch_device_links\` via \`$review_packet_effective_role_switch_authority\`
- P-MUSTANG 018 evidence details: deferred \`$review_packet_deferred_probe_detail\`; deferred chain hint \`$review_packet_deferred_probe_chain_hint\` / \`$review_packet_deferred_probe_chain_hint_status\`; waiting paths \`$review_packet_waiting_supplier_paths_detail\`; active suppliers \`$review_packet_waiting_supplier_active_detail\`; role switch \`$review_packet_role_switch_waiting_supplier_detail\`; role devices \`$review_packet_role_switch_device_link_detail\`; devlinks \`$review_packet_device_link_detail\`; DP altmode \`$review_packet_dp_altmode_detail\`
- D6 audit: \`$d6_audit_result\` / source \`$d6_audit_source_ref\` (\`$d6_audit_source_ref_status\`) / passes \`$d6_audit_pass_count\` / gaps \`$d6_audit_gap_count\`
- D6 rootfs bundle: \`$d6_rootfs_bundle\`; expected source \`$d6_rootfs_expected_source_ref\`, doc \`$d6_rootfs_expected_doc_path\`
- D6 gap keys: \`$d6_audit_gap_keys\`
- D6 auditor next step: \`$d6_audit_minimum_next_step\`
- D6 completion status: \`$d6_completion_audit_status\`
- D6 missing requirements: \`$d6_completion_missing_requirements\`
- D6 checklist statuses: lane identity \`$d6_checklist_lane_identity_status\`, rootfs bundle \`$d6_checklist_rootfs_bundle_review_status\`, boot identity \`$d6_checklist_expose_kernel_active_status/$d6_checklist_expose_pid1_status/$d6_checklist_no_stock_init_status/$d6_checklist_host_repeatable_boot_status\`, display \`$d6_checklist_built_in_display_text_status\`, keyboard \`$d6_checklist_keyboard_shell_input_status\`, rootfs readback \`$d6_checklist_rootfs_write_readback_status\`, reboot \`$d6_checklist_reboot_persistence_status\`, power cycle \`$d6_checklist_power_cycle_persistence_status\`, recovery doc \`$d6_checklist_image_source_partition_recovery_doc_status\`, reproduction \`$d6_checklist_non_operator_reproduction_status\`, evidence control \`$d6_checklist_evidence_control_transition_status\`
- D6 audit log: \`$d6_audit_log\`
- D6 gap file: \`$d6_audit_gap_file\`
- D6 gap summary: \`$d6_gap_summary_result\`; built-in shell/display \`$d6_gap_bucket_builtin_shell_display\`, USB keyboard \`$d6_gap_bucket_usb_keyboard_input\`, rootfs/persistence \`$d6_gap_bucket_rootfs_persistence\`, recovery/reproduction \`$d6_gap_bucket_recovery_reproduction\`
- D6 next minimum step: \`$d6_gap_minimum_next_step\`
- Retained Pixel candidate scan: \`$candidate_scan_result\`; scanned \`$candidate_scan_scanned\`, ready \`$candidate_scan_ready\`, malformed \`$candidate_scan_malformed\`
- Claim evidence: \`$claim_evidence\` (\`$claim_evidence_status\`)
- Claim plan window: \`$claim_since\` to \`$claim_expires\`; now \`$claim_now\`; expiry \`$claim_expiry\`; policy \`$CLAIM_PLAN_APPLY_POLICY\`

## Blockers

- Operator: \`$operator_blocker\`
- Gate: \`$gate_blocker\`
- Board claims: \`$board_claim_blockers\`
- Locks: \`$lock_blockers\`
- Board claim expiries: \`$board_claim_blocker_expiries\`
- Lock expiries: \`$lock_blocker_expiries\`
- Board claims expired: \`$board_claim_blocker_expired_resources\`
- Board claims missing expiry: \`$board_claim_blocker_missing_expiry_resources\`
- Locks expired: \`$lock_blocker_expired_resources\`
- Locks missing expiry: \`$lock_blocker_missing_expiry_resources\`
- Blocking claims release after: \`$blocking_claims_release_after_utc\`
- Other lane holders: \`$other_lane_claim_holders\`
- Green lane status: \`$green_lane_status\`
- Green next operator action: \`$green_next_operator_action\`
- Green supervisor: final \`$green_supervisor_final_result\`, action result \`$green_supervisor_action_result\`, progress stale \`$green_supervisor_progress_stale\`
- Remote Green 018: latest \`$remote_green_018_latest_result\`, stale \`$remote_green_018_latest_stale\`, review \`$remote_green_018_review_freshness_result\`, next result \`$remote_green_018_review_next_result\`, next candidate \`$remote_green_018_review_next_candidate\`, phone authorized \`$remote_green_018_review_phone_run_authorized\`, discriminator \`$remote_green_018_review_discriminator_summary\`, role-switch supplier values \`$remote_green_018_review_role_switch_waiting_supplier_values\`, active \`$remote_green_018_review_role_switch_waiting_supplier_active\`, device links \`$remote_green_018_review_role_switch_device_links\`
- Remote Green 018 details: deferred \`$remote_green_018_review_deferred_probe_detail\`; deferred chain hint \`$remote_green_018_review_deferred_probe_chain_hint\` / \`$remote_green_018_review_deferred_probe_chain_hint_status\`; waiting paths \`$remote_green_018_review_waiting_supplier_paths_detail\`; active suppliers \`$remote_green_018_review_waiting_supplier_active_detail\`; role switch \`$remote_green_018_review_role_switch_waiting_supplier_detail\`; role devices \`$remote_green_018_review_role_switch_device_link_detail\`; devlinks \`$remote_green_018_review_device_link_detail\`; DP altmode \`$remote_green_018_review_dp_altmode_detail\`

## Files

- Status: \`$STATUS_FILE\`
- Blocker summary: \`$BLOCKER_FILE\`
- D6 audit gaps: \`$D6_GAPS_FILE\`
- D6 audit gap summary: \`$D6_GAP_SUMMARY_FILE\`
- Retained candidate scan: \`$CANDIDATE_SCAN_FILE\`
- Claim plan: \`$CLAIM_PLAN_FILE\`
- Summary: \`$SUMMARY_FILE\`

## Wake-Up Sequence

1. Confirm the operator is present and an attended Pixel window is intended.
2. Regenerate the claim plan with \`$CLAIM_PLAN\` if the embedded window has expired.
3. Apply fresh board rows from \`claim-plan.txt\`.
4. On build-machine, create fresh lock owner files from \`claim-plan.txt\`.
5. Run the claim plan preflight command from \`claim-plan.txt\`.
6. If preflight reports \`mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE\`, run:
   \`$claim_execute_command\`
EOF

cat "$SUMMARY_FILE"

if [ "$claim_rc" -ne 0 ] || [ "$blocker_rc" -ne 0 ]; then
    exit 1
fi

if [ "$packet_result" = READY_FOR_OPERATOR_CONFIRMATION_AND_ATTENDED_LAUNCHER ]; then
    exit 0
fi

exit 3
