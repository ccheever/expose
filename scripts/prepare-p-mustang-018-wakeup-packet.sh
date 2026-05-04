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
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets"
STATUS_CHECKER="$SCRIPT_DIR/check-p-mustang-lane-status.sh"
CLAIM_PLAN="$SCRIPT_DIR/print-p-mustang-018-claim-plan.sh"
BLOCKER_SUMMARY="$SCRIPT_DIR/summarize-p-mustang-018-blocker.sh"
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

is_uint() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
        *) return 0 ;;
    esac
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
HANDOFF_FILE="$RUN_DIR/operator-handoff.md"
SUMMARY_FILE="$RUN_DIR/summary.txt"
D6_GAPS_FILE="$RUN_DIR/d6-audit-gaps.txt"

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

lane_status="$(value_or_missing lane_status "$STATUS_FILE")"
next_action="$(value_or_missing next_p_mustang_action "$STATUS_FILE")"
mustang_018_result="$(value_or_missing mustang_018_result "$STATUS_FILE")"
mustang_018_gate_gap_count="$(value_or_missing mustang_018_gate_gap_count "$STATUS_FILE")"
preflight_status="$(value_or_missing mustang_018_attended_preflight_status "$STATUS_FILE")"
preflight_gap_count="$(value_or_missing mustang_018_attended_preflight_gap_count "$STATUS_FILE")"
preflight_gaps="$(value_or_missing mustang_018_attended_preflight_gaps "$STATUS_FILE")"
wakeup_packet_command="$(value_or_missing mustang_018_wakeup_packet_command "$STATUS_FILE")"
build_machine_wakeup_packet_command="$(value_or_missing mustang_018_build_machine_wakeup_packet_command "$STATUS_FILE")"
source_ref="$(value_or_missing mustang_018_source_ref "$STATUS_FILE")"
source_ref_status="$(value_or_missing mustang_018_source_ref_status "$STATUS_FILE")"
summary_source_ref="$(value_or_missing mustang_018_summary_source_ref "$STATUS_FILE")"
d6_audit_result="$(value_or_missing d6_audit_result "$STATUS_FILE")"
d6_audit_gap_count="$(value_or_missing d6_audit_gap_count "$STATUS_FILE")"
d6_audit_gap_keys="$(value_or_missing d6_audit_gap_keys "$STATUS_FILE")"
d6_audit_log="$(value_or_missing d6_audit_log "$STATUS_FILE")"
d6_audit_gap_file="$D6_GAPS_FILE"
blocker_result="$(value_or_missing summary_result "$BLOCKER_FILE")"
operator_blocker="$(value_or_missing operator_blocker "$BLOCKER_FILE")"
gate_blocker="$(value_or_missing gate_blocker "$BLOCKER_FILE")"
board_claim_blockers="$(value_or_missing board_claim_blockers "$BLOCKER_FILE")"
lock_blockers="$(value_or_missing lock_blockers "$BLOCKER_FILE")"
source_ref_blocker="$(value_or_missing source_ref_blocker "$BLOCKER_FILE")"
source_ref_blockers="$(value_or_missing source_ref_blockers "$BLOCKER_FILE")"
blocker_count="$(value_or_missing blocker_count "$BLOCKER_FILE")"
claim_source_ref="$(value_or_missing source_ref "$CLAIM_PLAN_FILE")"
claim_source_ref_status="$(value_or_missing source_ref_status "$CLAIM_PLAN_FILE")"
claim_since="$(value_or_missing since_utc "$CLAIM_PLAN_FILE")"
claim_expires="$(value_or_missing expires_utc "$CLAIM_PLAN_FILE")"
claim_required_board="$(value_or_missing required_board_resources "$CLAIM_PLAN_FILE")"
claim_required_locks="$(value_or_missing required_lock_resources "$CLAIM_PLAN_FILE")"
claim_preflight_command="$(value_or_missing preflight_command "$CLAIM_PLAN_FILE")"
claim_execute_command="$(value_or_missing execute_command "$CLAIM_PLAN_FILE")"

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
    echo "blocker_summary_result=$blocker_result"
    echo "operator_blocker=$operator_blocker"
    echo "gate_blocker=$gate_blocker"
    echo "board_claim_blockers=$board_claim_blockers"
    echo "lock_blockers=$lock_blockers"
    echo "source_ref_blocker=$source_ref_blocker"
    echo "source_ref_blockers=$source_ref_blockers"
    echo "blocker_count=$blocker_count"
    echo "d6_audit_result=$d6_audit_result"
    echo "d6_audit_gap_count=$d6_audit_gap_count"
    echo "d6_audit_gap_keys=$d6_audit_gap_keys"
    echo "d6_audit_log=$d6_audit_log"
    echo "d6_audit_gap_file=$d6_audit_gap_file"
    echo "claim_plan_source_ref=$claim_source_ref"
    echo "claim_plan_source_ref_status=$claim_source_ref_status"
    echo "claim_plan_since_utc=$claim_since"
    echo "claim_plan_expires_utc=$claim_expires"
    echo "claim_plan_required_board_resources=$claim_required_board"
    echo "claim_plan_required_lock_resources=$claim_required_locks"
    echo "claim_plan_preflight_command=$claim_preflight_command"
    echo "claim_plan_execute_command=$claim_execute_command"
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
- Wake-up packet command: \`$wakeup_packet_command\`
- Build-machine wake-up packet command: \`$build_machine_wakeup_packet_command\`
- Source ref: \`$source_ref\`
- Source-ref blocker: \`$source_ref_blocker\` (\`$source_ref_blockers\`)
- D6 audit: \`$d6_audit_result\` / gaps \`$d6_audit_gap_count\`
- D6 gap keys: \`$d6_audit_gap_keys\`
- D6 audit log: \`$d6_audit_log\`
- D6 gap file: \`$d6_audit_gap_file\`

## Blockers

- Operator: \`$operator_blocker\`
- Gate: \`$gate_blocker\`
- Board claims: \`$board_claim_blockers\`
- Locks: \`$lock_blockers\`

## Files

- Status: \`$STATUS_FILE\`
- Blocker summary: \`$BLOCKER_FILE\`
- D6 audit gaps: \`$D6_GAPS_FILE\`
- Claim plan: \`$CLAIM_PLAN_FILE\`
- Summary: \`$SUMMARY_FILE\`

## Wake-Up Sequence

1. Confirm the operator is present and an attended Pixel window is intended.
2. Apply the board rows printed in \`claim-plan.txt\`.
3. On build-machine, create the lock owner files printed in \`claim-plan.txt\`.
4. Run the claim plan preflight command from \`claim-plan.txt\`.
5. If preflight reports \`mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE\`, run:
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
