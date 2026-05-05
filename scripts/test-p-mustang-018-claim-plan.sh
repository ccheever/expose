#!/bin/bash
# Expose OS - fixture tests for the P-MUSTANG 018 claim plan printer.
# @ref LLP 0134#atomic-locks - The wake-up plan must name the shared lock root and owner metadata without creating locks.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"

assert_contains() {
    local label="$1"
    local needle="$2"
    local haystack="$3"

    case "$haystack" in
        *"$needle"*) ;;
        *)
            echo "FAIL $label: missing '$needle'" >&2
            exit 1
            ;;
    esac
}

assert_not_exists() {
    local label="$1"
    local path="$2"

    if [ -e "$path" ]; then
        echo "FAIL $label: unexpected path exists: $path" >&2
        exit 1
    fi
}

expect_plan_failure() {
    local label="$1"
    local expected="$2"
    shift 2
    local out
    local rc
    local stderr

    out="$TMP_ROOT/$label.out"
    stderr="$TMP_ROOT/$label.stderr"

    set +e
    "$REPO_ROOT/scripts/print-p-mustang-018-claim-plan.sh" "$@" >"$out" 2>"$stderr"
    rc=$?
    set -e

    if [ "$rc" -eq 0 ]; then
        echo "FAIL $label: expected non-zero exit" >&2
        cat "$out" >&2
        exit 1
    fi
    if ! grep -Fq "$expected" "$stderr"; then
        echo "FAIL $label: missing stderr '$expected'" >&2
        cat "$stderr" >&2
        exit 1
    fi
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-claim-plan-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT
OUTPUT="$TMP_ROOT/plan.txt"
LOCK_ROOT="$TMP_ROOT/locks"
CLAIM_EVIDENCE="docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md"

P_MUSTANG_CLAIM_PLAN_SOURCE_REF=fixture-source-ref \
    "$REPO_ROOT/scripts/print-p-mustang-018-claim-plan.sh" \
    --since 2026-05-04T14:00:00Z \
    --minutes 45 \
    --holder "Codex P-MUSTANG" \
    --lock-root "$LOCK_ROOT" \
    >"$OUTPUT"

PLAN="$(cat "$OUTPUT")"

assert_contains result "plan_result=DRY_RUN_PRINT_ONLY" "$PLAN"
assert_contains phone "phone_run_authorized=no" "$PLAN"
assert_contains source_ref "source_ref=fixture-source-ref" "$PLAN"
assert_contains source_ref_status "source_ref_status=env_override" "$PLAN"
assert_contains evidence "evidence=$CLAIM_EVIDENCE" "$PLAN"
assert_contains evidence_status "evidence_status=present" "$PLAN"
assert_contains board_resources "required_board_resources=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write" "$PLAN"
assert_contains lock_resources "required_lock_resources=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write" "$PLAN"
assert_contains since "since_utc=2026-05-04T14:00:00Z" "$PLAN"
assert_contains expires "expires_utc=2026-05-04T14:45:00Z" "$PLAN"
assert_contains desired_operator_status "desired_board_header_operator_status_line=Operator status: available-attended-window" "$PLAN"
assert_contains operator_status_meaning "board_header_operator_status_line_meaning=desired_for_attended_window_not_current_state" "$PLAN"
assert_contains operator_status_compat "board_header_operator_status_line=Operator status: available-attended-window" "$PLAN"
assert_contains operator_row "| operator | Codex P-MUSTANG | P-MUSTANG | 2026-05-04T14:00:00Z | 2026-05-04T14:45:00Z | p-mustang-module-bind-audit-018 | \`$CLAIM_EVIDENCE\` |" "$PLAN"
assert_contains usb_row "| build-machine-usb-p-mustang | Codex P-MUSTANG | P-MUSTANG | 2026-05-04T14:00:00Z | 2026-05-04T14:45:00Z | p-mustang-module-bind-audit-018 | \`$CLAIM_EVIDENCE\` |" "$PLAN"
assert_contains owner_lane "lock_owner_build-machine-fastboot_begin
lane=P-MUSTANG" "$PLAN"
assert_contains owner_source_ref "source_ref=fixture-source-ref" "$PLAN"
assert_contains owner_resource "resource=build-machine-usb-p-mustang" "$PLAN"
assert_contains owner_evidence "evidence=$CLAIM_EVIDENCE" "$PLAN"
assert_contains lock_root "mkdir -p '$LOCK_ROOT'" "$PLAN"
assert_contains usb_lock_dir "mkdir '$LOCK_ROOT/build-machine-usb-p-mustang.lock'" "$PLAN"
assert_contains usb_lock_owner "cat > '$LOCK_ROOT/build-machine-usb-p-mustang.lock/owner'" "$PLAN"
assert_contains preflight "preflight_ready_check=mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE" "$PLAN"
assert_contains execute "execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute" "$PLAN"

assert_not_exists dry_run_did_not_create_lock_root "$LOCK_ROOT"

P_MUSTANG_CLAIM_PLAN_NOW_UTC=2026-05-04T15:00:00Z \
    "$REPO_ROOT/scripts/print-p-mustang-018-claim-plan.sh" --expires 2026-05-04T15:30:00Z >"$TMP_ROOT/env-now.txt"
ENV_PLAN="$(cat "$TMP_ROOT/env-now.txt")"
assert_contains env_since "since_utc=2026-05-04T15:00:00Z" "$ENV_PLAN"
assert_contains env_expires "expires_utc=2026-05-04T15:30:00Z" "$ENV_PLAN"

expect_plan_failure reversed_window "ERROR: --expires must be after --since." \
    --since 2026-05-04T15:00:00Z \
    --expires 2026-05-04T14:59:59Z

expect_plan_failure zero_length_window "ERROR: --expires must be after --since." \
    --since 2026-05-04T15:00:00Z \
    --expires 2026-05-04T15:00:00Z

echo "PASS p-mustang-018-claim-plan"
