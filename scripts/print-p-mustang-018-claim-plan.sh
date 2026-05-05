#!/bin/bash
# Expose OS - print the attended P-MUSTANG 018 claim/lock plan.
# @ref LLP 0134#claim-rules - Attended Porcelain phone work needs board claims and shared filesystem locks before execution.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/print-p-mustang-018-claim-plan.sh [options]

Prints the exact board rows and build-machine lock owner files needed before
the attended P-MUSTANG 018 run. This script is dry-run only: it does not edit
the fleet board, create locks, run adb/fastboot, or touch a phone.

Options:
  --since UTC        Claim start timestamp. Defaults to current UTC.
  --expires UTC      Claim expiration timestamp. Defaults to --since plus
                     --minutes.
  --minutes N        Claim duration when --expires is omitted. Default: 45.
  --holder TEXT      Board holder/agent. Default: Codex P-MUSTANG.
  --operation TEXT   Operation label. Default: p-mustang-module-bind-audit-018.
  --evidence PATH    Evidence/capsule path for board rows.
  --lock-host HOST   Host where filesystem locks must be created.
                     Default: build-machine.
  --lock-root DIR    Shared lock root on --lock-host.
                     Default: /home/ccheever/.expose/d6-fleet/locks.
  --worktree DIR     Worktree to record in lock owner files.
                     Default: /home/ccheever/projects/expose-p-mustang-main.
  -h, --help         Show this help.

Environment:
  P_MUSTANG_CLAIM_PLAN_NOW_UTC
                     Overrides the default current UTC timestamp for tests.
  P_MUSTANG_CLAIM_PLAN_SOURCE_REF
                     Overrides the default local git HEAD source ref for tests.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
BOARD_RESOURCES=(
    operator
    powered-hub-keyboard
    build-machine-adb-server
    build-machine-fastboot
    build-machine-usb-p-mustang
    pixel-destructive-write
)
LOCK_RESOURCES=(
    build-machine-adb-server
    build-machine-fastboot
    build-machine-usb-p-mustang
    pixel-destructive-write
)

HOLDER="Codex P-MUSTANG"
OPERATION="p-mustang-module-bind-audit-018"
EVIDENCE="docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md"
LOCK_HOST=build-machine
LOCK_ROOT="/home/ccheever/.expose/d6-fleet/locks"
WORKTREE="/home/ccheever/projects/expose-p-mustang-main"
MINUTES=45
SINCE=""
EXPIRES=""
SOURCE_REF=""
SOURCE_REF_STATUS=missing
EVIDENCE_STATUS=missing

join_csv() {
    local first=yes
    local value

    for value in "$@"; do
        if [ "$first" = yes ]; then
            printf '%s' "$value"
            first=no
        else
            printf ',%s' "$value"
        fi
    done
    printf '\n'
}

is_uint() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
        *) return 0 ;;
    esac
}

utc_now() {
    if [ -n "${P_MUSTANG_CLAIM_PLAN_NOW_UTC:-}" ]; then
        printf '%s\n' "$P_MUSTANG_CLAIM_PLAN_NOW_UTC"
    else
        date -u +%Y-%m-%dT%H:%M:%SZ
    fi
}

validate_utc() {
    case "$1" in
        ????-??-??T??:??:??Z) return 0 ;;
        *) return 1 ;;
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

add_minutes_utc() {
    local since="$1"
    local minutes="$2"

    date -u -d "${since%Z} UTC + $minutes minutes" +%Y-%m-%dT%H:%M:%SZ 2>/dev/null && return 0
    date -u -j -v+"$minutes"M -f "%Y-%m-%dT%H:%M:%SZ" "$since" +%Y-%m-%dT%H:%M:%SZ 2>/dev/null && return 0
    return 1
}

quote_single() {
    printf "%s" "$1" | sed "s/'/'\\\\''/g"
}

print_owner_body() {
    local resource="$1"

    printf 'lane=P-MUSTANG\n'
    printf 'agent=%s\n' "$HOLDER"
    printf 'source_ref=%s\n' "$SOURCE_REF"
    printf 'created_utc=%s\n' "$SINCE"
    printf 'expires_utc=%s\n' "$EXPIRES"
    printf 'operation=%s\n' "$OPERATION"
    printf 'worktree=%s\n' "$WORKTREE"
    printf 'resource=%s\n' "$resource"
    printf 'evidence=%s\n' "$EVIDENCE"
}

resolve_source_ref() {
    if [ -n "${P_MUSTANG_CLAIM_PLAN_SOURCE_REF:-}" ]; then
        SOURCE_REF="$P_MUSTANG_CLAIM_PLAN_SOURCE_REF"
        SOURCE_REF_STATUS=env_override
        return
    fi

    SOURCE_REF="$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null | tr -d '\r' || true)"
    if [ -n "$SOURCE_REF" ]; then
        SOURCE_REF_STATUS=local_git_head
    else
        SOURCE_REF=missing
        SOURCE_REF_STATUS=missing
    fi
}

resolve_evidence_status() {
    case "$EVIDENCE" in
        /*)
            if [ -f "$EVIDENCE" ]; then
                EVIDENCE_STATUS=present
            else
                EVIDENCE_STATUS=missing
            fi
            ;;
        *)
            if [ -f "$REPO_ROOT/$EVIDENCE" ]; then
                EVIDENCE_STATUS=present
            else
                EVIDENCE_STATUS=missing
            fi
            ;;
    esac
}

while [ "$#" -gt 0 ]; do
    case "$1" in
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
        --operation)
            [ "$#" -ge 2 ] || { echo "ERROR: --operation requires a value." >&2; exit 2; }
            OPERATION="$2"
            shift 2
            ;;
        --evidence)
            [ "$#" -ge 2 ] || { echo "ERROR: --evidence requires a value." >&2; exit 2; }
            EVIDENCE="$2"
            shift 2
            ;;
        --lock-host)
            [ "$#" -ge 2 ] || { echo "ERROR: --lock-host requires a value." >&2; exit 2; }
            LOCK_HOST="$2"
            shift 2
            ;;
        --lock-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --lock-root requires a value." >&2; exit 2; }
            LOCK_ROOT="$2"
            shift 2
            ;;
        --worktree)
            [ "$#" -ge 2 ] || { echo "ERROR: --worktree requires a value." >&2; exit 2; }
            WORKTREE="$2"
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

if [ -z "$SINCE" ]; then
    SINCE="$(utc_now)"
fi

if ! validate_utc "$SINCE"; then
    echo "ERROR: --since must look like YYYY-MM-DDTHH:MM:SSZ." >&2
    exit 2
fi

if [ -z "$EXPIRES" ]; then
    if ! EXPIRES="$(add_minutes_utc "$SINCE" "$MINUTES")"; then
        echo "ERROR: could not compute --expires from --since on this host; pass --expires explicitly." >&2
        exit 2
    fi
fi

if ! validate_utc "$EXPIRES"; then
    echo "ERROR: --expires must look like YYYY-MM-DDTHH:MM:SSZ." >&2
    exit 2
fi

if ! SINCE_EPOCH="$(utc_epoch "$SINCE")"; then
    echo "ERROR: --since is not a valid UTC timestamp." >&2
    exit 2
fi
if ! EXPIRES_EPOCH="$(utc_epoch "$EXPIRES")"; then
    echo "ERROR: --expires is not a valid UTC timestamp." >&2
    exit 2
fi
if [ "$EXPIRES_EPOCH" -le "$SINCE_EPOCH" ]; then
    echo "ERROR: --expires must be after --since." >&2
    exit 2
fi

resolve_source_ref
resolve_evidence_status

cat <<EOF
plan_result=DRY_RUN_PRINT_ONLY
phone_run_authorized=no
mutates_board=no
mutates_locks=no
touches_phone=no
lane=P-MUSTANG
holder=$HOLDER
operation=$OPERATION
evidence=$EVIDENCE
evidence_status=$EVIDENCE_STATUS
local_repo=$REPO_ROOT
source_ref=$SOURCE_REF
source_ref_status=$SOURCE_REF_STATUS
since_utc=$SINCE
expires_utc=$EXPIRES
claim_minutes=$MINUTES
lock_host=$LOCK_HOST
lock_root=$LOCK_ROOT
worktree=$WORKTREE
required_board_resources=$(join_csv "${BOARD_RESOURCES[@]}")
required_lock_resources=$(join_csv "${LOCK_RESOURCES[@]}")
desired_board_header_operator_status_line=Operator status: available-attended-window
board_header_operator_status_line_meaning=desired_for_attended_window_not_current_state
board_header_operator_status_line=Operator status: available-attended-window
preflight_ready_check=mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE
preflight_command=./scripts/watch-p-mustang-build-machine-status.sh --sync-remote --max-iterations 1 --interval-seconds 1 --status-root /tmp/p-mustang-018-pre-execute
execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
wakeup_sequence=update_board_header_and_rows_then_create_build_machine_locks_then_run_preflight_then_execute

board_rows_begin
EOF

for resource in "${BOARD_RESOURCES[@]}"; do
    printf '| %s | %s | P-MUSTANG | %s | %s | %s | `%s` |\n' \
        "$resource" "$HOLDER" "$SINCE" "$EXPIRES" "$OPERATION" "$EVIDENCE"
done

cat <<EOF
board_rows_end

lock_owner_files_begin
EOF

for resource in "${LOCK_RESOURCES[@]}"; do
    printf 'lock_owner_%s_begin\n' "$resource"
    print_owner_body "$resource"
    printf 'lock_owner_%s_end\n' "$resource"
done

cat <<EOF
lock_owner_files_end

lock_create_commands_begin
# Run these only on $LOCK_HOST after the board rows above are current and no
# live/expired conflicting owner files are present.
mkdir -p '$(quote_single "$LOCK_ROOT")'
EOF

for resource in "${LOCK_RESOURCES[@]}"; do
    lock_dir="$LOCK_ROOT/$resource.lock"
    printf "mkdir '%s' || { cat '%s/owner'; exit 1; }\n" \
        "$(quote_single "$lock_dir")" "$(quote_single "$lock_dir")"
    printf "cat > '%s/owner' <<'P_MUSTANG_OWNER'\n" "$(quote_single "$lock_dir")"
    print_owner_body "$resource"
    printf 'P_MUSTANG_OWNER\n'
done

cat <<EOF
lock_create_commands_end
EOF
