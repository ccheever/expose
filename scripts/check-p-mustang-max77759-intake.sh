#!/bin/bash
# Expose OS - verify the P-MUSTANG MAX77759 intake gate without touching the phone.
# @ref docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md#capsule - Porcelain can only reopen after a reviewed Green non-role-ladder result and board assignment.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"

DEFAULT_EVIDENCE_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence"
DEFAULT_BASELINE_DIR="$DEFAULT_EVIDENCE_ROOT/20260504T000514Z"
DEFAULT_BASELINE_PREFIX="expose-pixel-d4-017"
DEFAULT_ROOTFS_BUNDLE="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260505T072938Z-p-mustang-d6-metadata-rootfs-current-source"
DEFAULT_ROOTFS_SOURCE_REF="ab5a58e7b91fabba75f95ec72bf9e69a8b341dce"
DEFAULT_ROOTFS_DOC_PATH="docs/pixel-rootfs-target-decision.md"
DEFAULT_D6_MANIFEST="$REPO_ROOT/docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template"
DEFAULT_GREEN_CHAIN_SUMMARY="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/latest/summary.txt"
DEFAULT_GREEN_STATUS_FILE="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-status/latest.txt"
DEFAULT_GREEN_MAX77759_REVIEW_LOG="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs/latest/review.txt"
DEFAULT_GREEN_MAX77759_REVIEW_FALLBACK_DIR="$REPO_ROOT/docs/d6-fleet/runs"
DEFAULT_GREEN_MAX77759_REVIEW_FALLBACK_PATTERN="*-p-mustang-green-max77759-review-gate.md"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-58160DLCQ001ZL}"
EXPECTED_FINGERPRINT="${EXPECTED_FINGERPRINT:-google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys}"
EXPECTED_ROOTFS_SOURCE_REF="${EXPECTED_ROOTFS_SOURCE_REF:-}"
EXPECTED_ROOTFS_DOC_PATH="${EXPECTED_ROOTFS_DOC_PATH:-}"

usage() {
    cat >&2 <<EOF
Usage: ./scripts/check-p-mustang-max77759-intake.sh [options]

Options:
  --evidence-root DIR       Pixel evidence root for scanner
                            default: $DEFAULT_EVIDENCE_ROOT
  --baseline-dir DIR        P-MUSTANG 017 baseline bundle or aconfig dir
                            default: $DEFAULT_BASELINE_DIR
  --baseline-prefix NAME    Baseline filename stem
                            default: $DEFAULT_BASELINE_PREFIX
  --candidate-dir DIR       Optional single candidate bundle or aconfig dir
  --candidate-prefix NAME   Candidate filename stem when --candidate-dir is set
  --rootfs-bundle DIR       P-MUSTANG rootfs bundle for the D6 audit
                            default: $DEFAULT_ROOTFS_BUNDLE
  EXPECTED_ROOTFS_SOURCE_REF/EXPECTED_ROOTFS_DOC_PATH env vars pin
                            source/doc fields when reviewing the bundle;
                            defaults are used for the default bundle.
  --d6-manifest FILE        P-MUSTANG D6 claimed-run manifest/template
                            default: $DEFAULT_D6_MANIFEST
  --green-chain-summary FILE Read P-GREEN qualification-chain status
                            default: $DEFAULT_GREEN_CHAIN_SUMMARY
  --green-status-file FILE  Read P-GREEN lane status checker output
                            default: $DEFAULT_GREEN_STATUS_FILE
  --green-max77759-review-log FILE
                            Read P-GREEN MAX77759 handoff review output
                            default: $DEFAULT_GREEN_MAX77759_REVIEW_LOG
                            if the default file is absent, the newest
                            committed P-MUSTANG review-gate note is used
  --skip-green-chain        Do not report P-GREEN qualification-chain status
  --skip-green-status       Do not report P-GREEN lane status checker output
  --skip-green-max77759-review
                            Do not require reviewed P-GREEN handoff output
  --skip-artifacts          Do not check host-side Green artifact hashes
  --skip-d6-audit           Do not run the D6 completion audit
  --check-device            Also run serial-pinned read-only ADB/fastboot stock check
  --status-file FILE        Write final key/value status to FILE
  -h, --help                Show this help

Exit status:
  0  Intake artifacts pass and candidate evidence is ready for board review.
  3  Inputs are valid, but P-MUSTANG remains blocked.
  1  Required files are missing, malformed, or hash-mismatched.
  2  Bad command-line usage.

This script is read-only and never authorizes a phone run. A 0 result only
means the board can review a Porcelain replication request.
EOF
}

evidence_root="$DEFAULT_EVIDENCE_ROOT"
baseline_dir="$DEFAULT_BASELINE_DIR"
baseline_prefix="$DEFAULT_BASELINE_PREFIX"
candidate_dir=""
candidate_prefix=""
rootfs_bundle="$DEFAULT_ROOTFS_BUNDLE"
rootfs_expected_source_ref="$EXPECTED_ROOTFS_SOURCE_REF"
rootfs_expected_doc_path="$EXPECTED_ROOTFS_DOC_PATH"
d6_manifest="$DEFAULT_D6_MANIFEST"
green_chain_summary="$DEFAULT_GREEN_CHAIN_SUMMARY"
green_status_file="$DEFAULT_GREEN_STATUS_FILE"
green_max77759_review_log="$DEFAULT_GREEN_MAX77759_REVIEW_LOG"
green_max77759_review_log_explicit=no
skip_green_chain=no
skip_green_status=no
skip_green_max77759_review=no
skip_artifacts=no
skip_d6_audit=no
check_device=no
status_file=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --evidence-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --evidence-root needs a value" >&2; exit 2; }
            evidence_root="$2"
            shift 2
            ;;
        --baseline-dir)
            [ "$#" -ge 2 ] || { echo "ERROR: --baseline-dir needs a value" >&2; exit 2; }
            baseline_dir="$2"
            shift 2
            ;;
        --baseline-prefix)
            [ "$#" -ge 2 ] || { echo "ERROR: --baseline-prefix needs a value" >&2; exit 2; }
            baseline_prefix="$2"
            shift 2
            ;;
        --candidate-dir)
            [ "$#" -ge 2 ] || { echo "ERROR: --candidate-dir needs a value" >&2; exit 2; }
            candidate_dir="$2"
            shift 2
            ;;
        --candidate-prefix)
            [ "$#" -ge 2 ] || { echo "ERROR: --candidate-prefix needs a value" >&2; exit 2; }
            candidate_prefix="$2"
            shift 2
            ;;
        --rootfs-bundle)
            [ "$#" -ge 2 ] || { echo "ERROR: --rootfs-bundle needs a value" >&2; exit 2; }
            rootfs_bundle="$2"
            shift 2
            ;;
        --d6-manifest)
            [ "$#" -ge 2 ] || { echo "ERROR: --d6-manifest needs a value" >&2; exit 2; }
            d6_manifest="$2"
            shift 2
            ;;
        --green-chain-summary)
            [ "$#" -ge 2 ] || { echo "ERROR: --green-chain-summary needs a value" >&2; exit 2; }
            green_chain_summary="$2"
            shift 2
            ;;
        --green-status-file)
            [ "$#" -ge 2 ] || { echo "ERROR: --green-status-file needs a value" >&2; exit 2; }
            green_status_file="$2"
            shift 2
            ;;
        --green-max77759-review-log)
            [ "$#" -ge 2 ] || { echo "ERROR: --green-max77759-review-log needs a value" >&2; exit 2; }
            green_max77759_review_log="$2"
            green_max77759_review_log_explicit=yes
            shift 2
            ;;
        --skip-green-chain)
            skip_green_chain=yes
            shift
            ;;
        --skip-green-status)
            skip_green_status=yes
            shift
            ;;
        --skip-green-max77759-review)
            skip_green_max77759_review=yes
            shift
            ;;
        --skip-artifacts)
            skip_artifacts=yes
            shift
            ;;
        --skip-d6-audit)
            skip_d6_audit=yes
            shift
            ;;
        --check-device)
            check_device=yes
            shift
            ;;
        --status-file)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-file needs a value" >&2; exit 2; }
            status_file="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

if [ -n "$candidate_dir" ] && [ -z "$candidate_prefix" ]; then
    echo "ERROR: --candidate-prefix is required with --candidate-dir" >&2
    exit 2
fi

scanner="$SCRIPT_DIR/scan-p-mustang-replication-candidates.sh"
gate="$SCRIPT_DIR/check-p-mustang-replication-gate.sh"
reviewer="$SCRIPT_DIR/review-pixel-d6-metadata-rootfs-bundle.sh"
auditor="$SCRIPT_DIR/audit-p-mustang-d6-completion.sh"

for required in "$scanner" "$gate" "$auditor"; do
    if [ ! -x "$required" ]; then
        echo "ERROR: required script missing or not executable: $required" >&2
        exit 1
    fi
done

tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-max77759-intake.XXXXXX")"
trap 'rm -rf "$tmp_dir"' EXIT

pass_count=0
gap_count=0
info_count=0

status_line() {
    local status="$1"
    local gate_name="$2"
    local detail="$3"

    printf '%-5s %s - %s\n' "$status" "$gate_name" "$detail"
    case "$status" in
        PASS) pass_count=$((pass_count + 1)) ;;
        GAP) gap_count=$((gap_count + 1)) ;;
        INFO) info_count=$((info_count + 1)) ;;
    esac
}

if [ "$rootfs_bundle" = "$DEFAULT_ROOTFS_BUNDLE" ]; then
    rootfs_expected_source_ref="${rootfs_expected_source_ref:-$DEFAULT_ROOTFS_SOURCE_REF}"
    rootfs_expected_doc_path="${rootfs_expected_doc_path:-$DEFAULT_ROOTFS_DOC_PATH}"
fi

parse_field() {
    local file="$1"
    local key="$2"

    awk -v key="$key" '
        index($0, key "=") == 1 {
            print substr($0, length(key) + 2)
            found=1
            exit
        }
        END {
            if (!found) {
                print "missing"
            }
        }
    ' "$file"
}

audit_gap_keys() {
    local file="$1"

    awk '
        $1 == "GAP" {
            if (out == "") {
                out = $2
            } else {
                out = out "," $2
            }
        }
        END {
            if (out == "") {
                print "none"
            } else {
                print out
            }
        }
    ' "$file"
}

resolve_green_max77759_review_log() {
    local requested="$1"
    local fallback

    if [ -f "$requested" ]; then
        printf '%s\n' "$requested"
        return
    fi

    fallback="$(find "$DEFAULT_GREEN_MAX77759_REVIEW_FALLBACK_DIR" \
        -maxdepth 1 \
        -type f \
        -name "$DEFAULT_GREEN_MAX77759_REVIEW_FALLBACK_PATTERN" \
        -print 2>/dev/null | sort | tail -n 1)"
    if [ -n "$fallback" ]; then
        printf '%s\n' "$fallback"
        return
    fi

    printf '%s\n' "$requested"
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    else
        shasum -a 256 "$1" | awk '{ print $1 }'
    fi
}

check_hash() {
    local expected="$1"
    local path="$2"
    local label="$3"
    local actual

    if [ ! -f "$path" ]; then
        status_line GAP "artifact:$label" "missing $path"
        return
    fi

    actual="$(sha256_file "$path")"
    if [ "$actual" = "$expected" ]; then
        status_line PASS "artifact:$label" "$actual"
    else
        status_line GAP "artifact:$label" "expected $expected, got $actual"
    fi
}

green_max77759_review_requested_log="$green_max77759_review_log"
if [ "$skip_green_max77759_review" != yes ] && [ "$green_max77759_review_log_explicit" != yes ]; then
    green_max77759_review_log="$(resolve_green_max77759_review_log "$green_max77759_review_requested_log")"
fi

echo "P-MUSTANG MAX77759 intake check"
echo "repo_root=$REPO_ROOT"
echo "evidence_root=$evidence_root"
echo "baseline_dir=$baseline_dir"
echo "baseline_prefix=$baseline_prefix"
echo "candidate_dir=${candidate_dir:-scan}"
echo "rootfs_bundle=$rootfs_bundle"
echo "d6_manifest=$d6_manifest"
if [ -n "$status_file" ]; then
    echo "status_file=$status_file"
fi
if [ "$skip_green_chain" != yes ]; then
    echo "green_chain_summary=$green_chain_summary"
fi
if [ "$skip_green_status" != yes ]; then
    echo "green_status_file=$green_status_file"
fi
if [ "$skip_green_max77759_review" != yes ]; then
    echo "green_max77759_review_requested_log=$green_max77759_review_requested_log"
    echo "green_max77759_review_log=$green_max77759_review_log"
fi
echo

artifact_gaps_before="$gap_count"
if [ "$skip_artifacts" = yes ]; then
    status_line INFO artifacts "skipped"
else
    check_hash e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0 \
        "$EXPOSE_BUILD_ROOT/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/init_boot.img" \
        green_init_boot
    check_hash 2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749 \
        "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img" \
        green_boot
    check_hash e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66 \
        "$EXPOSE_BUILD_ROOT/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/pixel-google-charger-gcpm.modules.load" \
        green_module_list
    check_hash f84eeb04e750db784663a7522e2e490dd6c0e6662ccd8af94222a5921df5fff2 \
        "$EXPOSE_BUILD_ROOT/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/SHA256SUMS" \
        green_wrapper_sha256sums
    check_hash 28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50 \
        "$EXPOSE_BUILD_ROOT/kernel/worktrees/pixel-green-max77759-usbsw-20260504T001614Z/expose-p-green-max77759-usbsw-applied.diff" \
        green_patch_diff
    check_hash 58ff6dc43bfbb52574151318c7cfce1f02cfb20db099e453de123d7032c4ab70 \
        "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-pixel-direct-role-vbus-rootdiag-017-attended-wait.rc" \
        payload_rc
fi
artifact_gaps=$((gap_count - artifact_gaps_before))

if [ -x "$reviewer" ] && [ -d "$rootfs_bundle" ]; then
    rootfs_out="$tmp_dir/rootfs-review.txt"
    set +e
    EXPECTED_LANE=P-MUSTANG \
        EXPECTED_SERIAL="$EXPECTED_SERIAL" \
        EXPECTED_PRODUCT=mustang \
        EXPECTED_SOURCE_REF="$rootfs_expected_source_ref" \
        EXPECTED_ROOTFS_DOC_PATH="$rootfs_expected_doc_path" \
        "$reviewer" "$rootfs_bundle" >"$rootfs_out" 2>&1
    rootfs_rc=$?
    set -e
    rootfs_result="$(parse_field "$rootfs_out" result)"
    if [ "$rootfs_rc" -eq 0 ] && [ "$rootfs_result" = PASS ]; then
        status_line PASS rootfs_bundle_review "result=PASS"
    else
        status_line GAP rootfs_bundle_review "result=$rootfs_result rc=$rootfs_rc"
    fi
else
    status_line INFO rootfs_bundle_review "skipped or missing $rootfs_bundle"
fi

green_chain_result=skipped
green_recapture_result=skipped
green_recapture_adb_state=skipped
green_recapture_fastboot_present=skipped
green_recapture_usb_present=skipped
green_recapture_usb_sysfs_first_line=skipped

if [ "$skip_green_chain" = yes ]; then
    status_line INFO green_qualification_chain "skipped"
elif [ ! -f "$green_chain_summary" ]; then
    green_chain_result=missing
    green_recapture_result=missing
    green_recapture_adb_state=missing
    green_recapture_fastboot_present=missing
    green_recapture_usb_present=missing
    green_recapture_usb_sysfs_first_line=missing
    status_line INFO green_qualification_chain "missing $green_chain_summary"
else
    green_chain_result="$(parse_field "$green_chain_summary" result)"
    green_recapture_result="$(parse_field "$green_chain_summary" recapture_result)"
    green_recapture_adb_state="$(parse_field "$green_chain_summary" recapture_adb_state)"
    green_recapture_fastboot_present="$(parse_field "$green_chain_summary" recapture_fastboot_present)"
    green_recapture_usb_present="$(parse_field "$green_chain_summary" recapture_usb_present)"
    green_recapture_usb_sysfs_first_line="$(parse_field "$green_chain_summary" recapture_usb_sysfs_first_line)"
    status_line INFO green_qualification_chain \
        "result=$green_chain_result recapture=$green_recapture_result adb=$green_recapture_adb_state fastboot=$green_recapture_fastboot_present usb=$green_recapture_usb_present"
fi

green_status_lane=skipped
green_status_recapture_result=skipped
green_status_qualification_result=skipped
green_status_max77759_result=skipped
green_status_max77759_gate_gap_count=skipped

if [ "$skip_green_status" = yes ]; then
    status_line INFO green_lane_status "skipped"
elif [ ! -f "$green_status_file" ]; then
    green_status_lane=missing
    green_status_recapture_result=missing
    green_status_qualification_result=missing
    green_status_max77759_result=missing
    green_status_max77759_gate_gap_count=missing
    status_line INFO green_lane_status "missing $green_status_file"
else
    green_status_lane="$(parse_field "$green_status_file" lane_status)"
    green_status_recapture_result="$(parse_field "$green_status_file" recapture_result)"
    green_status_qualification_result="$(parse_field "$green_status_file" qualification_result)"
    green_status_max77759_result="$(parse_field "$green_status_file" max77759_result)"
    green_status_max77759_gate_gap_count="$(parse_field "$green_status_file" max77759_gate_gap_count)"
    status_line INFO green_lane_status \
        "lane_status=$green_status_lane recapture=$green_status_recapture_result qualification=$green_status_qualification_result max77759=$green_status_max77759_result gaps=$green_status_max77759_gate_gap_count"
fi

green_max77759_review_result=skipped
green_max77759_review_pass_count=skipped
green_max77759_review_gap_count=skipped
green_max77759_review_candidate_verdict=skipped
green_max77759_review_candidate_downstream=skipped
green_max77759_review_candidate_hid=skipped
green_max77759_review_candidate_input=skipped
green_max77759_review_candidate_usb_comm_true=skipped
green_max77759_review_passed=no

if [ "$skip_green_max77759_review" = yes ]; then
    green_max77759_review_passed=skipped
    status_line INFO green_max77759_review "skipped"
elif [ ! -f "$green_max77759_review_log" ]; then
    green_max77759_review_result=missing
    green_max77759_review_pass_count=missing
    green_max77759_review_gap_count=missing
    green_max77759_review_candidate_verdict=missing
    green_max77759_review_candidate_downstream=missing
    green_max77759_review_candidate_hid=missing
    green_max77759_review_candidate_input=missing
    green_max77759_review_candidate_usb_comm_true=missing
    status_line INFO green_max77759_review "missing $green_max77759_review_log"
else
    green_max77759_review_result="$(parse_field "$green_max77759_review_log" result)"
    green_max77759_review_pass_count="$(parse_field "$green_max77759_review_log" pass_count)"
    green_max77759_review_gap_count="$(parse_field "$green_max77759_review_log" gap_count)"
    green_max77759_review_candidate_verdict="$(parse_field "$green_max77759_review_log" candidate_verdict)"
    green_max77759_review_candidate_downstream="$(parse_field "$green_max77759_review_log" candidate_downstream)"
    green_max77759_review_candidate_hid="$(parse_field "$green_max77759_review_log" candidate_hid)"
    green_max77759_review_candidate_input="$(parse_field "$green_max77759_review_log" candidate_input)"
    green_max77759_review_candidate_usb_comm_true="$(parse_field "$green_max77759_review_log" candidate_usb_comm_true)"
    case "$green_max77759_review_result" in
        PASS_D4_KEYBOARD_CANDIDATE_NOT_D6|PASS_MAX77759_USB_DELTA_NOT_D6)
            green_max77759_review_passed=yes
            status_line PASS green_max77759_review \
                "result=$green_max77759_review_result verdict=$green_max77759_review_candidate_verdict"
            ;;
        *)
            status_line INFO green_max77759_review \
                "result=$green_max77759_review_result verdict=$green_max77759_review_candidate_verdict"
            ;;
    esac
fi

gate_ready=0
gate_malformed=0
gate_result=missing
candidate_scan_result=not_run
candidate_scan_scanned=0
candidate_scan_ready=0
candidate_scan_malformed=0
candidate_scan_log=none
gate_out=""
scan_out=""
if [ -n "$candidate_dir" ]; then
    gate_out="$tmp_dir/candidate-gate.txt"
    set +e
    "$gate" \
        --baseline-dir "$baseline_dir" \
        --baseline-prefix "$baseline_prefix" \
        --candidate-prefix "$candidate_prefix" \
        "$candidate_dir" >"$gate_out" 2>&1
    gate_rc=$?
    set -e
    gate_result="$(parse_field "$gate_out" gate_result)"
    gate_reason="$(parse_field "$gate_out" gate_reason)"
    candidate_scan_result=single_candidate
    candidate_scan_scanned=1
    candidate_scan_log="$gate_out"
    case "$gate_rc:$gate_result" in
        0:READY_FOR_BOARD_REVIEW)
            gate_ready=1
            candidate_scan_ready=1
            status_line PASS candidate_gate "$gate_result: $gate_reason"
            ;;
        3:*)
            status_line GAP candidate_gate "$gate_result: $gate_reason"
            ;;
        *)
            gate_malformed=1
            candidate_scan_malformed=1
            status_line GAP candidate_gate "malformed rc=$gate_rc result=$gate_result"
            ;;
    esac
else
    scan_out="$tmp_dir/candidate-scan.txt"
    set +e
    "$scanner" \
        --evidence-root "$evidence_root" \
        --baseline-dir "$baseline_dir" \
        --baseline-prefix "$baseline_prefix" >"$scan_out" 2>&1
    scan_rc=$?
    set -e
    scan_result="$(parse_field "$scan_out" scan_result)"
    scan_scanned="$(parse_field "$scan_out" scanned)"
    scan_ready="$(parse_field "$scan_out" ready)"
    scan_malformed="$(parse_field "$scan_out" malformed)"
    candidate_scan_result="$scan_result"
    candidate_scan_scanned="$scan_scanned"
    candidate_scan_ready="$scan_ready"
    candidate_scan_malformed="$scan_malformed"
    candidate_scan_log="$scan_out"
    case "$scan_rc:$scan_result" in
        0:READY_CANDIDATE_FOUND)
            gate_ready=1
            status_line PASS candidate_scan "ready=$scan_ready malformed=$scan_malformed"
            ;;
        3:NO_READY_CANDIDATES)
            status_line GAP candidate_scan "ready=$scan_ready malformed=$scan_malformed"
            ;;
        *)
            gate_malformed=1
            status_line GAP candidate_scan "malformed rc=$scan_rc result=$scan_result"
            ;;
    esac
    gate_result="$scan_result"
fi

d6_audit_result=skipped
d6_audit_source_ref=skipped
d6_audit_source_ref_status=skipped
d6_audit_gap_count=skipped
d6_audit_pass_count=skipped
d6_audit_exit_status=skipped
d6_audit_gap_keys=skipped
d6_audit_minimum_next_step=skipped
d6_objective=skipped
d6_required_deliverables=skipped
d6_required_evidence_paths=skipped
d6_completion_missing_requirements=skipped
d6_completion_audit_status=skipped
d6_prompt_to_artifact_checklist_items=skipped
d6_checklist_lane_identity_status=skipped
d6_checklist_expose_kernel_active_status=skipped
d6_checklist_expose_pid1_status=skipped
d6_checklist_no_stock_init_status=skipped
d6_checklist_host_repeatable_boot_status=skipped
d6_checklist_built_in_display_text_status=skipped
d6_checklist_keyboard_shell_input_status=skipped
d6_checklist_rootfs_bundle_review_status=skipped
d6_checklist_rootfs_write_readback_status=skipped
d6_checklist_reboot_persistence_status=skipped
d6_checklist_power_cycle_persistence_status=skipped
d6_checklist_image_source_partition_recovery_doc_status=skipped
d6_checklist_non_operator_reproduction_status=skipped
d6_checklist_evidence_control_transition_status=skipped
d6_audit_log=skipped
audit_out=""

if [ "$skip_d6_audit" = yes ]; then
    status_line INFO d6_audit "skipped"
else
    audit_out="$tmp_dir/d6-audit.txt"
    audit_args=(
        --manifest "$d6_manifest"
        --baseline-dir "$baseline_dir"
        --baseline-prefix "$baseline_prefix"
    )
    if [ -n "$candidate_dir" ]; then
        audit_args+=(--candidate-dir "$candidate_dir" --candidate-prefix "$candidate_prefix")
    else
        audit_args+=(--candidate-dir "$baseline_dir" --candidate-prefix "$baseline_prefix")
    fi
    if [ -d "$rootfs_bundle" ]; then
        audit_args+=(--rootfs-bundle "$rootfs_bundle")
    fi
    set +e
    EXPECTED_ROOTFS_SOURCE_REF="$rootfs_expected_source_ref" \
        EXPECTED_ROOTFS_DOC_PATH="$rootfs_expected_doc_path" \
        "$auditor" "${audit_args[@]}" >"$audit_out" 2>&1
    audit_rc=$?
    set -e
    d6_audit_exit_status="$audit_rc"
    d6_audit_result="$(parse_field "$audit_out" audit_result)"
    d6_audit_source_ref="$(parse_field "$audit_out" source_ref)"
    d6_audit_source_ref_status="$(parse_field "$audit_out" source_ref_status)"
    d6_audit_gap_count="$(parse_field "$audit_out" gap_count)"
    d6_audit_pass_count="$(parse_field "$audit_out" pass_count)"
    d6_audit_gap_keys="$(parse_field "$audit_out" d6_audit_gap_keys)"
    if [ "$d6_audit_gap_keys" = missing ]; then
        d6_audit_gap_keys="$(audit_gap_keys "$audit_out")"
    fi
    d6_audit_minimum_next_step="$(parse_field "$audit_out" d6_audit_minimum_next_step)"
    d6_objective="$(parse_field "$audit_out" d6_objective)"
    d6_required_deliverables="$(parse_field "$audit_out" d6_required_deliverables)"
    d6_required_evidence_paths="$(parse_field "$audit_out" d6_required_evidence_paths)"
    d6_completion_missing_requirements="$(parse_field "$audit_out" d6_completion_missing_requirements)"
    d6_completion_audit_status="$(parse_field "$audit_out" d6_completion_audit_status)"
    d6_prompt_to_artifact_checklist_items="$(parse_field "$audit_out" d6_prompt_to_artifact_checklist_items)"
    d6_checklist_lane_identity_status="$(parse_field "$audit_out" d6_checklist_lane_identity_status)"
    d6_checklist_expose_kernel_active_status="$(parse_field "$audit_out" d6_checklist_expose_kernel_active_status)"
    d6_checklist_expose_pid1_status="$(parse_field "$audit_out" d6_checklist_expose_pid1_status)"
    d6_checklist_no_stock_init_status="$(parse_field "$audit_out" d6_checklist_no_stock_init_status)"
    d6_checklist_host_repeatable_boot_status="$(parse_field "$audit_out" d6_checklist_host_repeatable_boot_status)"
    d6_checklist_built_in_display_text_status="$(parse_field "$audit_out" d6_checklist_built_in_display_text_status)"
    d6_checklist_keyboard_shell_input_status="$(parse_field "$audit_out" d6_checklist_keyboard_shell_input_status)"
    d6_checklist_rootfs_bundle_review_status="$(parse_field "$audit_out" d6_checklist_rootfs_bundle_review_status)"
    d6_checklist_rootfs_write_readback_status="$(parse_field "$audit_out" d6_checklist_rootfs_write_readback_status)"
    d6_checklist_reboot_persistence_status="$(parse_field "$audit_out" d6_checklist_reboot_persistence_status)"
    d6_checklist_power_cycle_persistence_status="$(parse_field "$audit_out" d6_checklist_power_cycle_persistence_status)"
    d6_checklist_image_source_partition_recovery_doc_status="$(parse_field "$audit_out" d6_checklist_image_source_partition_recovery_doc_status)"
    d6_checklist_non_operator_reproduction_status="$(parse_field "$audit_out" d6_checklist_non_operator_reproduction_status)"
    d6_checklist_evidence_control_transition_status="$(parse_field "$audit_out" d6_checklist_evidence_control_transition_status)"
    if [ "$audit_rc" -eq 0 ] && [ "$d6_audit_result" = PASS_D6_COMPLETE ]; then
        status_line PASS d6_audit "pass_count=$d6_audit_pass_count gap_count=$d6_audit_gap_count result=$d6_audit_result"
    else
        status_line INFO d6_audit "pass_count=$d6_audit_pass_count gap_count=$d6_audit_gap_count result=$d6_audit_result"
    fi
fi

if [ "$check_device" = yes ]; then
    adb_state="$(adb -s "$EXPECTED_SERIAL" get-state 2>/dev/null || true)"
    boot_completed="$(adb -s "$EXPECTED_SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
    fingerprint="$(adb -s "$EXPECTED_SERIAL" shell getprop ro.build.fingerprint 2>/dev/null | tr -d '\r' || true)"
    fastboot_row="$(fastboot devices 2>/dev/null | awk -v serial="$EXPECTED_SERIAL" '$1 == serial { print $0; found=1 } END { if (!found) print "" }')"

    if [ "$adb_state" = device ] &&
        [ "$boot_completed" = 1 ] &&
        [ "$fingerprint" = "$EXPECTED_FINGERPRINT" ] &&
        [ -z "$fastboot_row" ]; then
        status_line PASS device_stock "adb=device boot_completed=1 fastboot_rows=0"
    else
        status_line GAP device_stock "adb=$adb_state boot_completed=$boot_completed fastboot_row=${fastboot_row:-none}"
    fi
else
    status_line INFO device_stock "skipped"
fi

echo
echo "intake_summary:"
echo "pass_count=$pass_count"
echo "gap_count=$gap_count"
echo "info_count=$info_count"
echo "artifact_gaps=$artifact_gaps"
echo "gate_result=$gate_result"
echo "candidate_scan_result=$candidate_scan_result"
echo "candidate_scan_scanned=$candidate_scan_scanned"
echo "candidate_scan_ready=$candidate_scan_ready"
echo "candidate_scan_malformed=$candidate_scan_malformed"
echo "candidate_scan_log=$candidate_scan_log"
echo "d6_audit_source_ref=$d6_audit_source_ref"
echo "d6_audit_source_ref_status=$d6_audit_source_ref_status"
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

finish() {
    local result="$1"
    local rc="$2"

    echo "intake_result=$result"

    if [ -n "$status_file" ]; then
        local status_sidecar_base="$status_file"
        case "$status_sidecar_base" in
            *.txt) status_sidecar_base="${status_sidecar_base%.txt}" ;;
        esac

        mkdir -p "$(dirname "$status_file")"
        if [ -n "$audit_out" ] && [ -f "$audit_out" ]; then
            d6_audit_log="$status_sidecar_base-d6-audit.txt"
            cp "$audit_out" "$d6_audit_log"
        fi
        if [ -n "$candidate_scan_log" ] && [ -f "$candidate_scan_log" ]; then
            candidate_scan_log_src="$candidate_scan_log"
            if [ -n "$candidate_dir" ]; then
                candidate_scan_log="$status_sidecar_base-candidate-gate.txt"
            else
                candidate_scan_log="$status_sidecar_base-candidate-scan.txt"
            fi
            cp "$candidate_scan_log_src" "$candidate_scan_log"
        fi
        {
            echo "created_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
            echo "repo_root=$REPO_ROOT"
            echo "evidence_root=$evidence_root"
            echo "baseline_dir=$baseline_dir"
            echo "baseline_prefix=$baseline_prefix"
            echo "candidate_dir=${candidate_dir:-scan}"
            echo "candidate_prefix=${candidate_prefix:-}"
            echo "rootfs_bundle=$rootfs_bundle"
            echo "rootfs_expected_source_ref=$rootfs_expected_source_ref"
            echo "rootfs_expected_doc_path=$rootfs_expected_doc_path"
            echo "d6_manifest=$d6_manifest"
            echo "green_chain_summary=$green_chain_summary"
            echo "green_chain_result=$green_chain_result"
            echo "green_recapture_result=$green_recapture_result"
            echo "green_recapture_adb_state=$green_recapture_adb_state"
            echo "green_recapture_fastboot_present=$green_recapture_fastboot_present"
            echo "green_recapture_usb_present=$green_recapture_usb_present"
            echo "green_recapture_usb_sysfs_first_line=$green_recapture_usb_sysfs_first_line"
            echo "green_status_file=$green_status_file"
            echo "green_status_lane=$green_status_lane"
            echo "green_status_recapture_result=$green_status_recapture_result"
            echo "green_status_qualification_result=$green_status_qualification_result"
            echo "green_status_max77759_result=$green_status_max77759_result"
            echo "green_status_max77759_gate_gap_count=$green_status_max77759_gate_gap_count"
            echo "green_max77759_review_requested_log=$green_max77759_review_requested_log"
            echo "green_max77759_review_log_explicit=$green_max77759_review_log_explicit"
            echo "green_max77759_review_log=$green_max77759_review_log"
            echo "green_max77759_review_result=$green_max77759_review_result"
            echo "green_max77759_review_pass_count=$green_max77759_review_pass_count"
            echo "green_max77759_review_gap_count=$green_max77759_review_gap_count"
            echo "green_max77759_review_candidate_verdict=$green_max77759_review_candidate_verdict"
            echo "green_max77759_review_candidate_downstream=$green_max77759_review_candidate_downstream"
            echo "green_max77759_review_candidate_hid=$green_max77759_review_candidate_hid"
            echo "green_max77759_review_candidate_input=$green_max77759_review_candidate_input"
            echo "green_max77759_review_candidate_usb_comm_true=$green_max77759_review_candidate_usb_comm_true"
            echo "green_max77759_review_passed=$green_max77759_review_passed"
            echo "pass_count=$pass_count"
            echo "gap_count=$gap_count"
            echo "info_count=$info_count"
            echo "artifact_gaps=$artifact_gaps"
            echo "gate_result=$gate_result"
            echo "candidate_scan_result=$candidate_scan_result"
            echo "candidate_scan_scanned=$candidate_scan_scanned"
            echo "candidate_scan_ready=$candidate_scan_ready"
            echo "candidate_scan_malformed=$candidate_scan_malformed"
            echo "candidate_scan_log=$candidate_scan_log"
            echo "d6_audit_result=$d6_audit_result"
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
            echo "d6_audit_exit_status=$d6_audit_exit_status"
            echo "intake_result=$result"
            echo "exit_status=$rc"
        } >"$status_file"
        echo "status_file_written=$status_file"
    fi

    exit "$rc"
}

if [ "$artifact_gaps" -gt 0 ]; then
    finish ERROR_ARTIFACT_GAPS 1
fi

if [ "$gate_malformed" -gt 0 ]; then
    if [ "$green_max77759_review_result" = FAIL_MATCHES_BASELINE_SPLIT ]; then
        finish BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE 3
    fi
    finish ERROR_MALFORMED_CANDIDATE 1
fi

if [ "$gate_ready" -gt 0 ]; then
    if [ "$skip_green_max77759_review" != yes ] && [ "$green_max77759_review_passed" != yes ]; then
        finish BLOCKED_GREEN_MAX77759_REVIEW_REQUIRED 3
    fi
    finish READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL 0
fi

if [ "$green_max77759_review_result" = FAIL_MATCHES_BASELINE_SPLIT ]; then
    finish BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE 3
fi

finish BLOCKED_NO_READY_GREEN_CANDIDATE 3
