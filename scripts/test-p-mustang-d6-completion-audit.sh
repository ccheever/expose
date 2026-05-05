#!/bin/bash
# Expose OS - fixture tests for the P-MUSTANG D6 completion auditor.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
AUDITOR="$REPO_ROOT/scripts/audit-p-mustang-d6-completion.sh"
TEMPLATE="$REPO_ROOT/docs/d6-fleet/templates/p-mustang-d6-claimed-run.manifest.template"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file"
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

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    else
        shasum -a 256 "$1" | awk '{ print $1 }'
    fi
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

write_keyboard_fixture() {
    local dir="$1"
    local prefix="$2"

    write_split_fixture "$dir" "$prefix"
    printf 'usb1\nusb2\n1-0:1.0\n2-0:1.0\n1-1\n' >"$dir/$prefix-usb-devices-t60.txt"
    printf 'hidraw0\n' >"$dir/$prefix-class-hidraw-t60.txt"
    printf 'input1 event1\n' >"$dir/$prefix-class-input-t60.txt"
}

write_rootfs_bundle() {
    local bundle="$1"
    local source_ref="$2"
    local doc_path="$3"
    local label="fixture-p-mustang-rootfs"
    local payload_dir="$bundle/payload"
    local payload_bytes
    local busybox_sha
    local busybox_size

    mkdir -p "$payload_dir/d6/bin" "$payload_dir/d6/evidence"
    printf '#!/bin/sh\nexit 0\n' >"$payload_dir/d6/bin/busybox"
    chmod +x "$payload_dir/d6/bin/busybox"
    printf '#!/expose-metadata/d6/bin/busybox sh\nexit 0\n' >"$payload_dir/d6/init"
    chmod +x "$payload_dir/d6/init"
    {
        echo "target_serial=58160DLCQ001ZL"
        echo "target_product=mustang"
        echo "target=/expose-metadata/d6"
        echo "source_ref=$source_ref"
        echo "docs=$doc_path"
    } >"$payload_dir/d6/marker.txt"
    printf 'synthetic rootfs evidence fixture\n' >"$payload_dir/d6/evidence/README.txt"

    payload_bytes="$(find "$payload_dir" -type f -print0 | xargs -0 wc -c | awk '$2 == "total" { total = $1 } $2 != "total" { sum += $1 } END { print total ? total : sum + 0 }')"
    busybox_sha="$(sha256_file "$payload_dir/d6/bin/busybox")"
    busybox_size="$(wc -c <"$payload_dir/d6/bin/busybox" | tr -d ' ')"

    {
        echo "label=$label"
        echo "target_lane=P-MUSTANG"
        echo "target_serial=58160DLCQ001ZL"
        echo "target_product=mustang"
        echo "target_dir=/expose-metadata/d6"
        echo "payload_bytes=$payload_bytes"
        echo "metadata_budget_bytes=16777216"
        echo "busybox_sha256=$busybox_sha"
        echo "busybox_size=$busybox_size"
        echo "source_ref=$source_ref"
        echo "rootfs_doc_path=$doc_path"
    } >"$bundle/manifest.txt"

    tar -C "$payload_dir" -cf "$bundle/$label.tar" d6
    {
        printf '%s  %s\n' "$(sha256_file "$bundle/manifest.txt")" manifest.txt
        printf '%s  %s\n' "$(sha256_file "$bundle/$label.tar")" "$label.tar"
        printf '%s  %s\n' "$(sha256_file "$payload_dir/d6/bin/busybox")" d6/bin/busybox
        printf '%s  %s\n' "$(sha256_file "$payload_dir/d6/init")" d6/init
        printf '%s  %s\n' "$(sha256_file "$payload_dir/d6/marker.txt")" d6/marker.txt
        printf '%s  %s\n' "$(sha256_file "$payload_dir/d6/evidence/README.txt")" d6/evidence/README.txt
    } >"$bundle/SHA256SUMS"
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-d6-audit-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

baseline_dir="$TMP_ROOT/baseline"
candidate_split_dir="$TMP_ROOT/candidate-split"
candidate_keyboard_dir="$TMP_ROOT/candidate-keyboard"
rootfs_bundle="$TMP_ROOT/rootfs-bundle"
failure_out="$TMP_ROOT/failure.out"
success_out="$TMP_ROOT/success.out"
manifest="$TMP_ROOT/claimed.manifest"
evidence="$TMP_ROOT/evidence.txt"
source_ref="$(git -C "$REPO_ROOT" rev-parse HEAD | tr -d '\r')"
rootfs_doc_path="docs/pixel-rootfs-target-decision.md"

write_split_fixture "$baseline_dir" baseline
write_split_fixture "$candidate_split_dir" split
write_keyboard_fixture "$candidate_keyboard_dir" keyboard
write_rootfs_bundle "$rootfs_bundle" "$source_ref" "$rootfs_doc_path"
printf 'synthetic claimed D6 evidence fixture\n' >"$evidence"

set +e
"$AUDITOR" \
    --manifest "$TEMPLATE" \
    --baseline-dir "$baseline_dir" \
    --baseline-prefix baseline \
    --candidate-dir "$candidate_split_dir" \
    --candidate-prefix split >"$failure_out" 2>&1
failure_rc=$?
set -e

assert_eq template_rc 3 "$failure_rc"
assert_eq template_result FAIL_D6_INCOMPLETE "$(summary_value audit_result "$failure_out")"
assert_eq template_status FAIL "$(summary_value d6_completion_audit_status "$failure_out")"
assert_eq template_checklist_keyboard GAP "$(summary_value d6_checklist_keyboard_shell_input_status "$failure_out")"
assert_eq template_checklist_rootfs GAP "$(summary_value d6_checklist_rootfs_bundle_review_status "$failure_out")"
case "$(summary_value d6_audit_gap_keys "$failure_out")" in
    *manifest:built_in_display_text*|*usb_keyboard_candidate*|*rootfs_bundle_review*) ;;
    *)
        echo "FAIL template gap keys missing expected gates" >&2
        exit 1
        ;;
esac

{
    echo "lane=P-MUSTANG"
    echo "serial=58160DLCQ001ZL"
    echo "product=mustang"
    echo "expose_kernel_active=yes"
    echo "expose_kernel_evidence=$evidence"
    echo "expose_pid1=yes"
    echo "expose_pid1_evidence=$evidence"
    echo "no_stock_init=yes"
    echo "no_stock_init_evidence=$evidence"
    echo "host_repeatable_boot=yes"
    echo "host_repeatable_boot_evidence=$evidence"
    echo "built_in_display_text=yes"
    echo "display_text_evidence=$evidence"
    echo "keyboard_shell_input=yes"
    echo "keyboard_shell_input_evidence=$evidence"
    echo "rootfs_write_readback=yes"
    echo "rootfs_write_readback_evidence=$evidence"
    echo "reboot_persistence=yes"
    echo "reboot_persistence_evidence=$evidence"
    echo "power_cycle_persistence=yes"
    echo "power_cycle_persistence_evidence=$evidence"
    echo "image_source_partition_recovery_doc=yes"
    echo "image_source_partition_recovery_evidence=$evidence"
    echo "non_operator_reproduction=yes"
    echo "non_operator_reproduction_evidence=$evidence"
    echo "evidence_control_transition=yes"
    echo "evidence_control_transition_evidence=$evidence"
} >"$manifest"

"$AUDITOR" \
    --manifest "$manifest" \
    --baseline-dir "$baseline_dir" \
    --baseline-prefix baseline \
    --candidate-dir "$candidate_keyboard_dir" \
    --candidate-prefix keyboard \
    --rootfs-bundle "$rootfs_bundle" >"$success_out" 2>&1

assert_eq success_result PASS_D6_COMPLETE "$(summary_value audit_result "$success_out")"
assert_eq success_status PASS "$(summary_value d6_completion_audit_status "$success_out")"
assert_eq success_gaps 0 "$(summary_value gap_count "$success_out")"
assert_eq success_usb PROOF_D4_KEYBOARD_CANDIDATE "$(summary_value usb_candidate_verdict "$success_out")"
assert_eq success_objective porcelain_single_device_d6 "$(summary_value d6_objective "$success_out")"
assert_eq success_checklist_items lane_identity,expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_bundle_review,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition "$(summary_value d6_prompt_to_artifact_checklist_items "$success_out")"
assert_eq success_checklist_keyboard PASS "$(summary_value d6_checklist_keyboard_shell_input_status "$success_out")"
assert_eq success_checklist_rootfs PASS "$(summary_value d6_checklist_rootfs_bundle_review_status "$success_out")"
assert_eq success_checklist_repro PASS "$(summary_value d6_checklist_non_operator_reproduction_status "$success_out")"

echo "PASS p-mustang-d6-completion-audit"
