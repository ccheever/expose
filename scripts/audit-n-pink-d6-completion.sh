#!/bin/bash
# Expose OS - audit whether N-PINK evidence satisfies the D6 contract.
# @ref LLP 0120#what-d6-does-and-does-not-mean - D6 requires display, keyboard shell input, persistence, recovery, and reproduction on one device.
# @ref LLP 0134#n-pink - Pink is the sacrificial Nothing lane for installed boot and storage-risk work.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPECTED_LANE="${EXPECTED_LANE:-N-PINK}"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-003163628001520}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-FroggerPro}"
EXPECTED_TARGET_DIR="${EXPECTED_TARGET_DIR:-/expose-metadata/d6}"

usage() {
    cat >&2 <<EOF
Usage: ./scripts/audit-n-pink-d6-completion.sh [options]

Options:
  --manifest FILE          Key/value manifest for a claimed N-PINK D6 run
  --rootfs-bundle DIR      Optional host-side Nothing D6 metadata-rootfs bundle
  -h, --help               Show this help

The manifest is intentionally explicit. A D6 claim should set these keys to
yes only when the referenced evidence proves them on Pink serial
$EXPECTED_SERIAL:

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

rootfs_reviewer="$SCRIPT_DIR/review-nothing-d6-metadata-rootfs-bundle.sh"

if [ ! -x "$rootfs_reviewer" ]; then
    echo "ERROR: rootfs reviewer missing or not executable: $rootfs_reviewer" >&2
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

tmp_dir="$(mktemp -d "${TMPDIR:-/tmp}/n-pink-d6-audit.XXXXXX")"
trap 'rm -rf "$tmp_dir"' EXIT

pass_count=0
gap_count=0

status_line() {
    local status="$1"
    local gate="$2"
    local detail="$3"

    printf '%-5s %s - %s\n' "$status" "$gate" "$detail"
    if [ "$status" = PASS ]; then
        pass_count=$((pass_count + 1))
    else
        gap_count=$((gap_count + 1))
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

rootfs_review_result() {
    local file="$1"

    awk -F= '$1 == "result" { print $2; found=1; exit } END { if (!found) print "missing" }' "$file"
}

echo "$EXPECTED_LANE D6 Completion Audit"
echo "expected_lane=$EXPECTED_LANE"
echo "expected_serial=$EXPECTED_SERIAL"
echo "expected_product=$EXPECTED_PRODUCT"
echo "expected_target_dir=$EXPECTED_TARGET_DIR"
echo "manifest=${manifest_file:-none}"
echo "rootfs_bundle=${rootfs_bundle:-none}"
echo "repo_root=$REPO_ROOT"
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
expect_manifest_yes keyboard_shell_input
expect_manifest_yes rootfs_write_readback
expect_manifest_yes reboot_persistence
expect_manifest_yes power_cycle_persistence
expect_manifest_yes image_source_partition_recovery_doc
expect_manifest_yes non_operator_reproduction
expect_manifest_yes evidence_control_transition

expect_manifest_path expose_kernel_evidence
expect_manifest_path expose_pid1_evidence
expect_manifest_path no_stock_init_evidence
expect_manifest_path host_repeatable_boot_evidence
expect_manifest_path display_text_evidence
expect_manifest_path keyboard_shell_input_evidence
expect_manifest_path rootfs_write_readback_evidence
expect_manifest_path reboot_persistence_evidence
expect_manifest_path power_cycle_persistence_evidence
expect_manifest_path image_source_partition_recovery_evidence
expect_manifest_path non_operator_reproduction_evidence
expect_manifest_path evidence_control_transition_evidence

if [ -n "$rootfs_bundle" ]; then
    rootfs_review="$tmp_dir/rootfs-review.txt"
    set +e
    EXPECTED_TARGET_DIR="$EXPECTED_TARGET_DIR" \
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
    status_line GAP rootfs_bundle_review "no Nothing rootfs bundle supplied"
fi

echo
echo "pass_count=$pass_count"
echo "gap_count=$gap_count"

if [ "$gap_count" -eq 0 ]; then
    echo "audit_result=PASS_D6_COMPLETE"
    exit 0
fi

echo "audit_result=FAIL_D6_INCOMPLETE"
exit 3
