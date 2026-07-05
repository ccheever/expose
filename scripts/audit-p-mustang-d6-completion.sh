#!/bin/bash
# Expose OS - audit whether Pixel lane evidence satisfies the D6 contract
# @ref LLP 0120#what-d6-does-and-does-not-mean - D6 requires display, keyboard shell input, persistence, recovery, and reproduction on one device
# @ref LLP 0134#fleet-lanes - P-MUSTANG is a controlled Pixel evidence lane, not the sacrificial Pixel storage lane

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
DEFAULT_BASELINE_DIR="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z"
DEFAULT_BASELINE_PREFIX="expose-pixel-d4-017"
EXPECTED_LANE="${EXPECTED_LANE:-P-MUSTANG}"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-58160DLCQ001ZL}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-mustang}"
EXPECTED_ROOTFS_SOURCE_REF="${EXPECTED_ROOTFS_SOURCE_REF:-}"
EXPECTED_ROOTFS_DOC_PATH="${EXPECTED_ROOTFS_DOC_PATH:-}"
AUDIT_USAGE_NAME="${AUDIT_USAGE_NAME:-$(basename "$0")}"
D6_OBJECTIVE="${D6_OBJECTIVE:-porcelain_single_device_d6}"
D6_REQUIRED_DELIVERABLES=expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition
D6_REQUIRED_EVIDENCE_PATHS=expose_kernel_evidence,expose_pid1_evidence,no_stock_init_evidence,host_repeatable_boot_evidence,display_text_evidence,keyboard_shell_input_evidence,rootfs_write_readback_evidence,reboot_persistence_evidence,power_cycle_persistence_evidence,image_source_partition_recovery_evidence,non_operator_reproduction_evidence,evidence_control_transition_evidence
SOURCE_REF="$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null | tr -d '\r' || true)"
SOURCE_REF_STATUS=local_git_head
if [ -z "$SOURCE_REF" ]; then
    SOURCE_REF=missing
    SOURCE_REF_STATUS=missing
fi

usage() {
    cat >&2 <<EOF
Usage: ./scripts/$AUDIT_USAGE_NAME [options]

Options:
  --manifest FILE          Key/value manifest for a claimed $EXPECTED_LANE D6 run
  --candidate-dir DIR      Pixel USB evidence bundle or aconfig directory
                            default: $DEFAULT_BASELINE_DIR
  --candidate-prefix NAME  Filename stem in the candidate directory
                            default: $DEFAULT_BASELINE_PREFIX
  --baseline-dir DIR       Pixel 017 USB baseline bundle or aconfig dir
                            default: $DEFAULT_BASELINE_DIR
  --baseline-prefix NAME   Pixel 017 baseline filename stem
                            default: $DEFAULT_BASELINE_PREFIX
  --rootfs-bundle DIR      Optional host-side Pixel D6 metadata-rootfs bundle
  -h, --help               Show this help

Environment:
  EXPECTED_ROOTFS_SOURCE_REF Optional source_ref expected in the rootfs bundle.
  EXPECTED_ROOTFS_DOC_PATH   Optional docs/rootfs_doc_path expected in the bundle.

The manifest is intentionally explicit. A D6 claim should set these keys to
yes only when the referenced evidence proves them on the expected lane:

  lane=$EXPECTED_LANE
  serial=$EXPECTED_SERIAL
  product=$EXPECTED_PRODUCT
  expose_kernel_active=yes
  expose_pid1=yes
  no_stock_init=yes
  host_repeatable_boot=yes
  built_in_display_text=yes
  keyboard_shell_input=yes
  rootfs_write_readback=yes
  reboot_persistence=yes
  power_cycle_persistence=yes
  image_source_partition_recovery_doc=yes
  non_operator_reproduction=yes
  evidence_control_transition=yes

Each yes gate also needs a matching evidence path visible to the audit host:

  expose_kernel_evidence=/path/or/repo-relative/path
  expose_pid1_evidence=/path/or/repo-relative/path
  no_stock_init_evidence=/path/or/repo-relative/path
  host_repeatable_boot_evidence=/path/or/repo-relative/path
  display_text_evidence=/path/or/repo-relative/path
  keyboard_shell_input_evidence=/path/or/repo-relative/path
  rootfs_write_readback_evidence=/path/or/repo-relative/path
  reboot_persistence_evidence=/path/or/repo-relative/path
  power_cycle_persistence_evidence=/path/or/repo-relative/path
  image_source_partition_recovery_evidence=/path/or/repo-relative/path
  non_operator_reproduction_evidence=/path/or/repo-relative/path
  evidence_control_transition_evidence=/path/or/repo-relative/path

Exit status:
  0  All D6 gates pass.
  3  Evidence was inspected, but one or more D6 gates are missing.
  1  Inputs are missing or malformed.
  2  Bad command-line usage.
EOF
}

manifest_file=""
candidate_dir="$DEFAULT_BASELINE_DIR"
candidate_prefix="$DEFAULT_BASELINE_PREFIX"
baseline_dir="$DEFAULT_BASELINE_DIR"
baseline_prefix="$DEFAULT_BASELINE_PREFIX"
rootfs_bundle=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --manifest)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --manifest needs a value" >&2
                exit 2
            }
            manifest_file="$2"
            shift 2
            ;;
        --candidate-dir)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --candidate-dir needs a value" >&2
                exit 2
            }
            candidate_dir="$2"
            shift 2
            ;;
        --candidate-prefix)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --candidate-prefix needs a value" >&2
                exit 2
            }
            candidate_prefix="$2"
            shift 2
            ;;
        --baseline-dir)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --baseline-dir needs a value" >&2
                exit 2
            }
            baseline_dir="$2"
            shift 2
            ;;
        --baseline-prefix)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --baseline-prefix needs a value" >&2
                exit 2
            }
            baseline_prefix="$2"
            shift 2
            ;;
        --rootfs-bundle)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --rootfs-bundle needs a value" >&2
                exit 2
            }
            rootfs_bundle="$2"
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

comparator="$SCRIPT_DIR/compare-pixel-usb-evidence-signals.sh"
rootfs_reviewer="$SCRIPT_DIR/review-pixel-d6-metadata-rootfs-bundle.sh"

if [ ! -x "$comparator" ]; then
    echo "ERROR: comparator missing or not executable: $comparator" >&2
    exit 1
fi

if [ ! -d "$baseline_dir" ]; then
    echo "ERROR: baseline directory not found: $baseline_dir" >&2
    exit 1
fi

if [ ! -d "$candidate_dir" ]; then
    echo "ERROR: candidate directory not found: $candidate_dir" >&2
    exit 1
fi

if [ -n "$manifest_file" ] && [ ! -f "$manifest_file" ]; then
    echo "ERROR: manifest file not found: $manifest_file" >&2
    exit 1
fi

if [ -n "$rootfs_bundle" ] && [ ! -d "$rootfs_bundle" ]; then
    echo "ERROR: rootfs bundle directory not found: $rootfs_bundle" >&2
    exit 1
fi

tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-d6-audit.XXXXXX")"
trap 'rm -rf "$tmp_dir"' EXIT

pass_count=0
gap_count=0
d6_audit_gap_keys=""

append_csv_unique() {
    local current="$1"
    local value="$2"

    case ",$current," in
        *",$value,"*) printf '%s\n' "$current" ;;
        ,,) printf '%s\n' "$value" ;;
        *) printf '%s,%s\n' "$current" "$value" ;;
    esac
}

d6_minimum_next_step_from_gap_keys() {
    local gap_keys="$1"
    local old_ifs="$IFS"
    local key
    local builtin_shell_display=no
    local usb_keyboard_input=no
    local rootfs_persistence=no
    local recovery_reproduction=no

    case "$gap_keys" in
        ''|missing|none|skipped)
            printf 'none\n'
            return
            ;;
    esac

    IFS=,
    for key in $gap_keys; do
        IFS="$old_ifs"
        case "$key" in
            manifest:expose_kernel_active|manifest:expose_pid1|manifest:no_stock_init|manifest:host_repeatable_boot|manifest:built_in_display_text|manifest:expose_kernel_evidence|manifest:expose_pid1_evidence|manifest:no_stock_init_evidence|manifest:host_repeatable_boot_evidence|manifest:display_text_evidence|expose_kernel_active|expose_pid1|no_stock_init|host_repeatable_boot|built_in_display_text|expose_kernel_evidence|expose_pid1_evidence|no_stock_init_evidence|host_repeatable_boot_evidence|display_text_evidence)
                builtin_shell_display=yes
                ;;
            usb_keyboard_candidate|manifest:keyboard_shell_input|manifest:keyboard_shell_input_*|keyboard_shell_input|keyboard_shell_input_*)
                usb_keyboard_input=yes
                ;;
            manifest:rootfs_write_readback*|manifest:reboot_persistence*|manifest:power_cycle_persistence*|rootfs_write_readback*|reboot_persistence*|power_cycle_persistence*)
                rootfs_persistence=yes
                ;;
            manifest:image_source_partition_recovery_doc*|manifest:image_source_partition_recovery_evidence*|manifest:non_operator_reproduction*|manifest:evidence_control_transition*|image_source_partition_recovery_doc*|image_source_partition_recovery_evidence*|non_operator_reproduction*|evidence_control_transition*)
                recovery_reproduction=yes
                ;;
        esac
        IFS=,
    done
    IFS="$old_ifs"

    if [ "$builtin_shell_display" = yes ] || [ "$usb_keyboard_input" = yes ]; then
        printf 'attended_018_module_bind_audit_before_rootfs_persistence\n'
    elif [ "$rootfs_persistence" = yes ]; then
        printf 'rootfs_readback_and_persistence_after_keyboard_positive\n'
    elif [ "$recovery_reproduction" = yes ]; then
        printf 'recovery_reproduction_and_evidence_control_after_d6_run\n'
    else
        printf 'review_remaining_d6_gaps\n'
    fi
}

gap_key_present() {
    local key="$1"

    case ",${d6_audit_gap_keys:-}," in
        *",$key,"*) return 0 ;;
        *) return 1 ;;
    esac
}

checklist_status_for() {
    local keys="$1"
    local old_ifs="$IFS"
    local key
    local status=PASS

    IFS=,
    for key in $keys; do
        IFS="$old_ifs"
        if gap_key_present "$key"; then
            status=GAP
            break
        fi
        IFS=,
    done
    IFS="$old_ifs"

    printf '%s\n' "$status"
}

emit_checklist_item() {
    local name="$1"
    local required_keys="$2"
    local evidence="$3"

    echo "d6_checklist_${name}_status=$(checklist_status_for "$required_keys")"
    echo "d6_checklist_${name}_required=$required_keys"
    echo "d6_checklist_${name}_evidence=$evidence"
}

status_line() {
    local status="$1"
    local gate="$2"
    local detail="$3"

    printf '%-5s %s - %s\n' "$status" "$gate" "$detail"
    if [ "$status" = PASS ]; then
        pass_count=$((pass_count + 1))
    else
        gap_count=$((gap_count + 1))
        d6_audit_gap_keys="$(append_csv_unique "$d6_audit_gap_keys" "$gate")"
    fi
}

manifest_value() {
    local key="$1"

    if [ -z "$manifest_file" ]; then
        echo "missing"
        return
    fi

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
    ' "$manifest_file"
}

expect_manifest_value() {
    local key="$1"
    local expected="$2"
    local value

    value="$(manifest_value "$key")"
    if [ "$value" = "$expected" ]; then
        status_line PASS "manifest:$key" "$value"
    else
        status_line GAP "manifest:$key" "expected $expected, got $value"
    fi
}

expect_manifest_yes() {
    local key="$1"

    expect_manifest_value "$key" yes
}

resolve_manifest_path() {
    local value="$1"

    case "$value" in
        /*)
            printf '%s\n' "$value"
            ;;
        missing|'')
            printf '%s\n' "$value"
            ;;
        *)
            printf '%s/%s\n' "$REPO_ROOT" "$value"
            ;;
    esac
}

expect_manifest_path() {
    local key="$1"
    local value
    local path

    value="$(manifest_value "$key")"
    path="$(resolve_manifest_path "$value")"
    if [ "$value" != missing ] && [ -n "$value" ] && [ -e "$path" ]; then
        status_line PASS "manifest:$key" "$value"
    else
        status_line GAP "manifest:$key" "expected existing path, got $value"
    fi
}

candidate_value() {
    local file="$1"
    local key="$2"

    awk -F '|' -v key="$key" '
        {
            left=$1
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", left)
            if (left == key) {
                value=$3
                gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
                print value
                found=1
                exit
            }
        }
        END {
            if (!found) {
                print "missing"
            }
        }
    ' "$file"
}

rootfs_review_result() {
    local file="$1"

    awk -F= '$1 == "result" { print $2; found=1; exit } END { if (!found) print "missing" }' "$file"
}

echo "$EXPECTED_LANE D6 Completion Audit"
echo "expected_lane=$EXPECTED_LANE"
echo "expected_serial=$EXPECTED_SERIAL"
echo "expected_product=$EXPECTED_PRODUCT"
echo "manifest=${manifest_file:-none}"
echo "baseline_dir=$baseline_dir"
echo "baseline_prefix=$baseline_prefix"
echo "candidate_dir=$candidate_dir"
echo "candidate_prefix=$candidate_prefix"
echo "rootfs_bundle=${rootfs_bundle:-none}"
echo "repo_root=$REPO_ROOT"
echo "source_ref=$SOURCE_REF"
echo "source_ref_status=$SOURCE_REF_STATUS"
echo

if [ -n "$manifest_file" ]; then
    status_line PASS manifest_present "$manifest_file"
else
    status_line GAP manifest_present "missing claimed-run manifest"
fi

expect_manifest_value lane "$EXPECTED_LANE"
expect_manifest_value serial "$EXPECTED_SERIAL"
expect_manifest_value product "$EXPECTED_PRODUCT"
expect_manifest_yes expose_kernel_active
expect_manifest_yes expose_pid1
expect_manifest_yes no_stock_init
expect_manifest_yes host_repeatable_boot
expect_manifest_yes built_in_display_text
expect_manifest_path expose_kernel_evidence
expect_manifest_path expose_pid1_evidence
expect_manifest_path no_stock_init_evidence
expect_manifest_path host_repeatable_boot_evidence
expect_manifest_path display_text_evidence

usb_compare="$tmp_dir/usb-compare.txt"
set +e
"$comparator" \
    --baseline-prefix "$baseline_prefix" \
    --candidate-prefix "$candidate_prefix" \
    "$baseline_dir" "$candidate_dir" >"$usb_compare" 2>&1
compare_rc=$?
set -e

if [ "$compare_rc" -ne 0 ]; then
    status_line GAP usb_comparator "exit=$compare_rc"
else
    status_line PASS usb_comparator "exit=0"
fi

candidate_verdict="$(candidate_value "$usb_compare" verdict)"
candidate_downstream="$(candidate_value "$usb_compare" downstream)"
candidate_hid="$(candidate_value "$usb_compare" hid)"
candidate_input="$(candidate_value "$usb_compare" input)"

if [ "$candidate_verdict" = PROOF_D4_KEYBOARD_CANDIDATE ]; then
    status_line PASS usb_keyboard_candidate "$candidate_verdict"
else
    status_line GAP usb_keyboard_candidate "verdict=$candidate_verdict downstream=$candidate_downstream hid=$candidate_hid input=$candidate_input"
fi

if [ "$(manifest_value keyboard_shell_input)" = yes ] &&
    [ "$candidate_verdict" = PROOF_D4_KEYBOARD_CANDIDATE ]; then
    status_line PASS manifest:keyboard_shell_input "yes with USB downstream/HID/input evidence"
else
    status_line GAP manifest:keyboard_shell_input "requires manifest yes plus PROOF_D4_KEYBOARD_CANDIDATE, got manifest=$(manifest_value keyboard_shell_input), verdict=$candidate_verdict"
fi
expect_manifest_path keyboard_shell_input_evidence

if [ -n "$rootfs_bundle" ]; then
    rootfs_review="$tmp_dir/rootfs-review.txt"
    set +e
    EXPECTED_LANE="$EXPECTED_LANE" \
        EXPECTED_SERIAL="$EXPECTED_SERIAL" \
        EXPECTED_PRODUCT="$EXPECTED_PRODUCT" \
        EXPECTED_SOURCE_REF="$EXPECTED_ROOTFS_SOURCE_REF" \
        EXPECTED_ROOTFS_DOC_PATH="$EXPECTED_ROOTFS_DOC_PATH" \
        "$rootfs_reviewer" "$rootfs_bundle" >"$rootfs_review" 2>&1
    rootfs_rc=$?
    set -e
    rootfs_result="$(rootfs_review_result "$rootfs_review")"
    if [ "$rootfs_rc" -eq 0 ] && [ "$rootfs_result" = PASS ]; then
        status_line PASS rootfs_bundle_review "result=PASS"
    else
        status_line GAP rootfs_bundle_review "exit=$rootfs_rc result=$rootfs_result"
    fi
else
    status_line GAP rootfs_bundle_review "no $EXPECTED_LANE Pixel rootfs bundle supplied"
fi

expect_manifest_yes rootfs_write_readback
expect_manifest_yes reboot_persistence
expect_manifest_yes power_cycle_persistence
expect_manifest_yes image_source_partition_recovery_doc
expect_manifest_yes non_operator_reproduction
expect_manifest_yes evidence_control_transition
expect_manifest_path rootfs_write_readback_evidence
expect_manifest_path reboot_persistence_evidence
expect_manifest_path power_cycle_persistence_evidence
expect_manifest_path image_source_partition_recovery_evidence
expect_manifest_path non_operator_reproduction_evidence
expect_manifest_path evidence_control_transition_evidence

echo
echo "usb_candidate_verdict=$candidate_verdict"
echo "usb_candidate_downstream=$candidate_downstream"
echo "usb_candidate_hid=$candidate_hid"
echo "usb_candidate_input=$candidate_input"
echo "pass_count=$pass_count"
echo "gap_count=$gap_count"
echo "d6_audit_gap_keys=${d6_audit_gap_keys:-none}"
echo "d6_audit_minimum_next_step=$(d6_minimum_next_step_from_gap_keys "${d6_audit_gap_keys:-none}")"
echo "d6_objective=$D6_OBJECTIVE"
echo "d6_required_deliverables=$D6_REQUIRED_DELIVERABLES"
echo "d6_required_evidence_paths=$D6_REQUIRED_EVIDENCE_PATHS"
echo "d6_completion_missing_requirements=${d6_audit_gap_keys:-none}"
echo "d6_prompt_to_artifact_checklist_items=lane_identity,expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_bundle_review,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition"
emit_checklist_item lane_identity \
    "manifest_present,manifest:lane,manifest:serial,manifest:product" \
    "manifest=${manifest_file:-none}"
emit_checklist_item expose_kernel_active \
    "manifest:expose_kernel_active,manifest:expose_kernel_evidence" \
    "manifest:expose_kernel_active,manifest:expose_kernel_evidence"
emit_checklist_item expose_pid1 \
    "manifest:expose_pid1,manifest:expose_pid1_evidence" \
    "manifest:expose_pid1,manifest:expose_pid1_evidence"
emit_checklist_item no_stock_init \
    "manifest:no_stock_init,manifest:no_stock_init_evidence" \
    "manifest:no_stock_init,manifest:no_stock_init_evidence"
emit_checklist_item host_repeatable_boot \
    "manifest:host_repeatable_boot,manifest:host_repeatable_boot_evidence" \
    "manifest:host_repeatable_boot,manifest:host_repeatable_boot_evidence"
emit_checklist_item built_in_display_text \
    "manifest:built_in_display_text,manifest:display_text_evidence" \
    "manifest:built_in_display_text,manifest:display_text_evidence"
emit_checklist_item keyboard_shell_input \
    "usb_keyboard_candidate,manifest:keyboard_shell_input,manifest:keyboard_shell_input_evidence" \
    "usb_comparator,manifest:keyboard_shell_input,manifest:keyboard_shell_input_evidence"
emit_checklist_item rootfs_bundle_review \
    "rootfs_bundle_review" \
    "rootfs_bundle=${rootfs_bundle:-none}"
emit_checklist_item rootfs_write_readback \
    "manifest:rootfs_write_readback,manifest:rootfs_write_readback_evidence" \
    "manifest:rootfs_write_readback,manifest:rootfs_write_readback_evidence"
emit_checklist_item reboot_persistence \
    "manifest:reboot_persistence,manifest:reboot_persistence_evidence" \
    "manifest:reboot_persistence,manifest:reboot_persistence_evidence"
emit_checklist_item power_cycle_persistence \
    "manifest:power_cycle_persistence,manifest:power_cycle_persistence_evidence" \
    "manifest:power_cycle_persistence,manifest:power_cycle_persistence_evidence"
emit_checklist_item image_source_partition_recovery_doc \
    "manifest:image_source_partition_recovery_doc,manifest:image_source_partition_recovery_evidence" \
    "manifest:image_source_partition_recovery_doc,manifest:image_source_partition_recovery_evidence"
emit_checklist_item non_operator_reproduction \
    "manifest:non_operator_reproduction,manifest:non_operator_reproduction_evidence" \
    "manifest:non_operator_reproduction,manifest:non_operator_reproduction_evidence"
emit_checklist_item evidence_control_transition \
    "manifest:evidence_control_transition,manifest:evidence_control_transition_evidence" \
    "manifest:evidence_control_transition,manifest:evidence_control_transition_evidence"

if [ "$gap_count" -eq 0 ]; then
    echo "d6_completion_audit_status=PASS"
    echo "audit_result=PASS_D6_COMPLETE"
    exit 0
fi

echo "d6_completion_audit_status=FAIL"
echo "audit_result=FAIL_D6_INCOMPLETE"
exit 3
