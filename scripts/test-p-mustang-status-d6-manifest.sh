#!/bin/bash
# Expose OS - regression test for manifest-backed P-MUSTANG D6 status

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
INTAKE="$SCRIPT_DIR/check-p-mustang-max77759-intake.sh"
MANIFEST="$REPO_ROOT/docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template"
D6_DELIVERABLES=expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition
D6_CHECKLIST_ITEMS=lane_identity,expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_bundle_review,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition

tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-status-d6-manifest-test.XXXXXX")"
trap 'rm -rf "$tmp_dir"' EXIT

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

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file"
}

assert_value() {
    local key="$1"
    local expected="$2"
    local file="$3"
    local actual

    actual="$(summary_value "$key" "$file")"
    if [ "$actual" != "$expected" ]; then
        echo "FAIL $key expected $expected got ${actual:-missing}" >&2
        echo "status_file=$file" >&2
        exit 1
    fi
}

baseline_dir="$tmp_dir/baseline"
candidate_dir="$tmp_dir/candidate"
status_file="$tmp_dir/intake-status.txt"
expected_source_ref="$(git -C "$REPO_ROOT" rev-parse HEAD | tr -d '\r')"

write_split_fixture "$baseline_dir" baseline
write_split_fixture "$candidate_dir" candidate

set +e
"$INTAKE" \
    --baseline-dir "$baseline_dir" \
    --baseline-prefix baseline \
    --candidate-dir "$candidate_dir" \
    --candidate-prefix candidate \
    --skip-artifacts \
    --skip-green-chain \
    --skip-green-status \
    --skip-green-max77759-review \
    --rootfs-bundle "$tmp_dir/missing-rootfs-bundle" \
    --status-file "$status_file" >/dev/null 2>&1
rc=$?
set -e

if [ "$rc" -ne 3 ]; then
    echo "FAIL expected intake exit 3 for blocked synthetic split, got $rc" >&2
    exit 1
fi

assert_value d6_manifest "$MANIFEST" "$status_file"
assert_value d6_audit_result FAIL_D6_INCOMPLETE "$status_file"
assert_value d6_audit_source_ref "$expected_source_ref" "$status_file"
assert_value d6_audit_source_ref_status local_git_head "$status_file"
assert_value d6_audit_pass_count 5 "$status_file"
assert_value d6_audit_gap_count 26 "$status_file"
assert_value d6_audit_minimum_next_step attended_018_module_bind_audit_before_rootfs_persistence "$status_file"
assert_value d6_objective porcelain_single_device_d6 "$status_file"
assert_value d6_required_deliverables "$D6_DELIVERABLES" "$status_file"
assert_value d6_completion_audit_status FAIL "$status_file"
assert_value d6_prompt_to_artifact_checklist_items "$D6_CHECKLIST_ITEMS" "$status_file"
assert_value d6_checklist_lane_identity_status PASS "$status_file"
assert_value d6_checklist_keyboard_shell_input_status GAP "$status_file"
assert_value d6_checklist_rootfs_bundle_review_status GAP "$status_file"
assert_value d6_checklist_non_operator_reproduction_status GAP "$status_file"
case "$(summary_value d6_audit_gap_keys "$status_file")" in
    *manifest:keyboard_shell_input*|*rootfs_bundle_review*) ;;
    *)
        echo "FAIL d6_audit_gap_keys missing expected D6 gap names" >&2
        exit 1
        ;;
esac
[ -f "$(summary_value d6_audit_log "$status_file")" ] || {
    echo "FAIL d6_audit_log missing" >&2
    exit 1
}
assert_value d6_audit_exit_status 3 "$status_file"
assert_value candidate_scan_result single_candidate "$status_file"
assert_value candidate_scan_scanned 1 "$status_file"
assert_value candidate_scan_ready 0 "$status_file"
assert_value candidate_scan_malformed 0 "$status_file"
[ -f "$(summary_value candidate_scan_log "$status_file")" ] || {
    echo "FAIL candidate_scan_log missing" >&2
    exit 1
}
assert_value intake_result BLOCKED_NO_READY_GREEN_CANDIDATE "$status_file"

echo "PASS p-mustang-status-d6-manifest"
