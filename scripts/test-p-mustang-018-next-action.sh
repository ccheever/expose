#!/bin/bash
# Expose OS - no-device fixtures for P-MUSTANG 018 next-action classification.
# @ref LLP 0134#p-mustang - reviewed Porcelain evidence chooses the next source-backed branch.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-next-action.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

write_log() {
    local path="$1"
    shift

    {
        echo "result=$1"
        echo "gap_count=$2"
        echo "verdict=$3"
        echo "marker_done=${4:-yes}"
        echo "gcpm_present=${5:-yes}"
        echo "tcpm_present=${6:-yes}"
        echo "max77759_bind_present=${7:-yes}"
        echo "xhci_present=${8:-no}"
        echo "downstream=${9:-no}"
        shift 9 || true
        echo "hid=${1:-no}"
        echo "input=${2:-no}"
        echo "tcpm_debug_log_present=${3:-yes}"
        echo "usb_comm_true=${4:-no}"
        echo "deferred_probe_listed=${5:-no}"
        echo "waiting_supplier_active=${6:-no}"
        echo "dp_altmode_active=${7:-no}"
    } >"$path"
}

expect_case() {
    local name="$1"
    local expected_rc="$2"
    local expected_next="$3"
    shift 3
    local log="$TMP_ROOT/$name.review.txt"
    local out="$TMP_ROOT/$name.out"
    local rc

    write_log "$log" "$@"
    set +e
    "$SCRIPT_DIR/classify-p-mustang-018-review-next-action.sh" "$log" >"$out"
    rc=$?
    set -e

    if [ "$rc" -ne "$expected_rc" ]; then
        echo "FAIL $name rc expected=$expected_rc actual=$rc" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -qx "next_result=$expected_next" "$out"; then
        echo "FAIL $name next_result expected=$expected_next" >&2
        cat "$out" >&2
        exit 1
    fi
    echo "PASS $name next_result=$expected_next"
}

expect_case keyboard_candidate 0 READY_D4_KEYBOARD_CANDIDATE_REVIEW \
    PASS_018_POSITIVE_USB_DELTA_REVIEW_REQUIRED 0 PROOF_D4_KEYBOARD_CANDIDATE_REVIEW yes yes yes yes yes yes yes no yes no no no no

expect_case missing_power_chain 0 READY_POWER_TCPCI_CHAIN_FIX \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes no yes yes no no no no yes no no no no

expect_case supplier_followup 0 READY_SUPPLIER_DEFER_FOLLOWUP \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN yes yes yes yes no no no no yes no yes yes no

expect_case dp_altmode_followup 0 READY_DP_ALTMODE_FOLLOWUP \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_INCONCLUSIVE_REVIEW yes yes yes yes no no no no yes no no no yes

expect_case inconclusive 3 BLOCKED_INCONCLUSIVE_SOURCE_REVIEW \
    PASS_018_BIND_AUDIT_CLASSIFIED 0 BIND_AUDIT_INCONCLUSIVE_REVIEW yes yes yes yes no no no no yes no no no no

expect_case review_gaps 1 BLOCKED_REVIEW_GAPS \
    FAIL_REVIEW_GAPS 2 BIND_AUDIT_INCONCLUSIVE_REVIEW yes yes yes yes no no no no yes no no no no
