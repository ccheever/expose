#!/bin/bash
# Expose OS - local attended launcher for P-MUSTANG module/bind audit 018.
# @ref LLP 0134#p-mustang - Porcelain phone work is claim-gated and operator-attended for powered-hub moves.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-p-mustang-module-bind-audit-018-attended-local.sh [--execute] [options]

Options:
  --execute                    Start the build-machine runner and speak the
                               Porcelain hub/restore prompts. Dry-run by
                               default.
  --build-host HOST            SSH host for the Linux build machine.
                               Default: build-machine.
  --remote-repo PATH           Remote expose checkout.
                               Default: /home/ccheever/projects/expose-p-mustang-main.
  --remote-build-root PATH     Remote EXPOSE_BUILD_ROOT.
                               Default: /home/ccheever/expose-build.
  --hub-dwell-seconds SECONDS  Time to leave Porcelain on the powered hub after
                               fastboot boot completes before restore prompt.
                               Default: 60.
  --hook-timeout SECONDS       Wait for the post-fastboot-boot hook sentinel.
                               Default: 240.
  --allow-remote-ref-mismatch  Allow --execute even if the remote checkout HEAD
                               differs from this local checkout HEAD. Default:
                               block before any remote runner starts.
  --allow-remote-dirty         Allow --execute even if the remote checkout has
                               uncommitted or untracked files. Default: block
                               before any remote runner starts.
  --allow-local-launcher-dirty Allow --execute when this launcher file has
                               uncommitted local changes. Default: block
                               before any remote runner starts.
  -h, --help                   Show this help.

Dry-run mode runs the remote P-MUSTANG artifact gate only; it does not speak,
create board claims, create locks, or touch the phone. Execute mode first runs
the no-device attended preflight and writes its blocker summary, then relies on
the remote runner to re-enforce current P-MUSTANG board rows and build-machine
locks before any phone command. If the remote runner completes, execute mode
also runs the no-device remote 018 review packet and records its next-action
summary in the local launcher summary.
EOF
}

BUILD_HOST="${BUILD_HOST:-build-machine}"
REMOTE_REPO="${REMOTE_REPO:-/home/ccheever/projects/expose-p-mustang-main}"
REMOTE_BUILD_ROOT="${REMOTE_BUILD_ROOT:-/home/ccheever/expose-build}"
HUB_DWELL_SECONDS="${HUB_DWELL_SECONDS:-60}"
HOOK_TIMEOUT_SECONDS="${HOOK_TIMEOUT_SECONDS:-240}"
EXECUTE=no
ALLOW_REMOTE_REF_MISMATCH=no
ALLOW_REMOTE_DIRTY=no
ALLOW_LOCAL_LAUNCHER_DIRTY=no

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE=yes
            shift
            ;;
        --build-host)
            [ "$#" -ge 2 ] || { echo "ERROR: --build-host needs a value" >&2; exit 2; }
            BUILD_HOST="$2"
            shift 2
            ;;
        --remote-repo)
            [ "$#" -ge 2 ] || { echo "ERROR: --remote-repo needs a value" >&2; exit 2; }
            REMOTE_REPO="$2"
            shift 2
            ;;
        --remote-build-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --remote-build-root needs a value" >&2; exit 2; }
            REMOTE_BUILD_ROOT="$2"
            shift 2
            ;;
        --hub-dwell-seconds)
            [ "$#" -ge 2 ] || { echo "ERROR: --hub-dwell-seconds needs a value" >&2; exit 2; }
            HUB_DWELL_SECONDS="$2"
            shift 2
            ;;
        --hook-timeout)
            [ "$#" -ge 2 ] || { echo "ERROR: --hook-timeout needs a value" >&2; exit 2; }
            HOOK_TIMEOUT_SECONDS="$2"
            shift 2
            ;;
        --allow-remote-ref-mismatch)
            ALLOW_REMOTE_REF_MISMATCH=yes
            shift
            ;;
        --allow-remote-dirty)
            ALLOW_REMOTE_DIRTY=yes
            shift
            ;;
        --allow-local-launcher-dirty)
            ALLOW_LOCAL_LAUNCHER_DIRTY=yes
            shift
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

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

local_git_head() {
    git -C "$LOCAL_REPO" rev-parse HEAD 2>/dev/null | tr -d '\r' || true
}

local_git_status_count() {
    git -C "$LOCAL_REPO" status --short 2>/dev/null | wc -l | tr -d '[:space:]' || true
}

local_git_path_status_count() {
    git -C "$LOCAL_REPO" status --short -- "$1" 2>/dev/null | wc -l | tr -d '[:space:]' || true
}

remote_quote() {
    printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"
}

speak() {
    local message="$1"

    printf 'say_text=%s\n' "$message" | tee -a "$SUMMARY_FILE"
    if command -v say >/dev/null 2>&1; then
        say "$message"
    else
        printf 'SAY: %s\n' "$message"
    fi
}

remote_git_head() {
    ssh "$BUILD_HOST" "git -C $(remote_quote "$REMOTE_REPO") rev-parse HEAD 2>/dev/null" 2>/dev/null | tr -d '\r' || true
}

remote_git_status_count() {
    ssh "$BUILD_HOST" "git -C $(remote_quote "$REMOTE_REPO") status --short 2>/dev/null | wc -l | tr -d '[:space:]'" 2>/dev/null | tr -d '\r' || true
}

remote_file_exists() {
    local path="$1"

    ssh "$BUILD_HOST" "test -f $(remote_quote "$path")" >/dev/null 2>&1
}

remote_readlink() {
    local path="$1"

    ssh "$BUILD_HOST" "readlink -f $(remote_quote "$path") 2>/dev/null" 2>/dev/null | tr -d '\r' || true
}

remote_summary_value() {
    local key="$1"
    local path="$2"

    if [ -z "$path" ]; then
        return
    fi

    ssh "$BUILD_HOST" "awk -F= -v key=$(remote_quote "$key") '\$1 == key { print substr(\$0, length(key) + 2); exit }' $(remote_quote "$path") 2>/dev/null" 2>/dev/null | tr -d '\r' || true
}

local_summary_value() {
    local key="$1"
    local path="$2"

    if [ -z "$path" ] || [ ! -f "$path" ]; then
        return
    fi

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$path" 2>/dev/null | tr -d '\r' || true
}

append_remote_summary_values() {
    local path="$1"
    shift

    local key
    local value

    if [ -z "$path" ]; then
        return
    fi

    for key in "$@"; do
        value="$(remote_summary_value "$key" "$path")"
        printf 'remote_%s=%s\n' "$key" "${value:-missing}"
    done | tee -a "$SUMMARY_FILE"
}

append_previous_wrapper_summary_values() {
    local path="$1"
    shift

    local key
    local value

    if [ -z "$path" ]; then
        return
    fi

    for key in "$@"; do
        value="$(remote_summary_value "$key" "$path")"
        printf 'previous_wrapper_%s=%s\n' "$key" "${value:-missing}"
    done | tee -a "$SUMMARY_FILE"
}

remote_board_operator_status() {
    local board_file="$REMOTE_REPO/docs/d6-fleet/board.md"

    ssh "$BUILD_HOST" "awk -F: '\$1 == \"Operator status\" { value = substr(\$0, index(\$0, \":\") + 1); gsub(/^[[:space:]]+|[[:space:]]+$/, \"\", value); print value; exit }' $(remote_quote "$board_file") 2>/dev/null" 2>/dev/null | tr -d '\r' || true
}

run_execute_preflight() {
    local remote_status_dir="$REMOTE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/$STAMP"
    local remote_status_file="$remote_status_dir/preflight-status.txt"
    local remote_cmd

    remote_cmd="cd $(remote_quote "$REMOTE_REPO") && mkdir -p $(remote_quote "$remote_status_dir") && EXPOSE_BUILD_ROOT=$(remote_quote "$REMOTE_BUILD_ROOT") ./scripts/check-p-mustang-lane-status.sh --status-file $(remote_quote "$remote_status_file")"
    echo "execute_preflight_remote_command=$remote_cmd" >>"$SUMMARY_FILE"
    echo "execute_preflight_status_file=$PREFLIGHT_STATUS_FILE" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_log=$PREFLIGHT_LOG" | tee -a "$SUMMARY_FILE"

    set +e
    ssh "$BUILD_HOST" "$remote_cmd" >"$PREFLIGHT_STATUS_FILE" 2>"$PREFLIGHT_LOG"
    PREFLIGHT_RC=$?
    set -e

    echo "execute_preflight_exit_code=$PREFLIGHT_RC" | tee -a "$SUMMARY_FILE"

    if [ -x "$BLOCKER_SUMMARIZER" ]; then
        "$BLOCKER_SUMMARIZER" "$PREFLIGHT_STATUS_FILE" >"$PREFLIGHT_BLOCKER_SUMMARY" 2>"$PREFLIGHT_BLOCKER_LOG" || {
            {
                echo "summary_result=ERROR_SUMMARIZER_FAILED"
                echo "phone_run_authorized=no"
                echo "status_file=$PREFLIGHT_STATUS_FILE"
                echo "summarizer=$BLOCKER_SUMMARIZER"
            } >"$PREFLIGHT_BLOCKER_SUMMARY"
        }
    else
        {
            echo "summary_result=ERROR_SUMMARIZER_MISSING"
            echo "phone_run_authorized=no"
            echo "status_file=$PREFLIGHT_STATUS_FILE"
            echo "summarizer=$BLOCKER_SUMMARIZER"
        } >"$PREFLIGHT_BLOCKER_SUMMARY"
    fi

    echo "execute_preflight_blocker_summary=$PREFLIGHT_BLOCKER_SUMMARY" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_attended_status=$(local_summary_value mustang_018_attended_preflight_status "$PREFLIGHT_STATUS_FILE")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_gap_count=$(local_summary_value mustang_018_attended_preflight_gap_count "$PREFLIGHT_STATUS_FILE")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_lane_status=$(local_summary_value lane_status "$PREFLIGHT_STATUS_FILE")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_next_action=$(local_summary_value next_p_mustang_action "$PREFLIGHT_STATUS_FILE")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_summary_result=$(local_summary_value summary_result "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_summary_source_ref=$(local_summary_value mustang_018_summary_source_ref "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_source_ref=$(local_summary_value mustang_018_source_ref "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_source_ref_status=$(local_summary_value mustang_018_source_ref_status "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_operator_blocker=$(local_summary_value operator_blocker "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_gate_blocker=$(local_summary_value gate_blocker "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_board_claim_blockers=$(local_summary_value board_claim_blockers "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_lock_blockers=$(local_summary_value lock_blockers "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_source_ref_blocker=$(local_summary_value source_ref_blocker "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
    echo "execute_preflight_source_ref_blockers=$(local_summary_value source_ref_blockers "$PREFLIGHT_BLOCKER_SUMMARY")" | tee -a "$SUMMARY_FILE"
}

run_remote_review_packet() {
    local wrapper_summary="$1"
    local remote_cmd
    local packet_rc
    local key
    local value

    if [ -z "$wrapper_summary" ]; then
        echo "post_run_review_packet_status=skipped_missing_wrapper_summary" | tee -a "$SUMMARY_FILE"
        return 0
    fi

    remote_cmd="$REMOTE_BASE ./scripts/review-p-mustang-018-and-plan-next.sh --wrapper-summary $(remote_quote "$wrapper_summary")"
    echo "post_run_review_packet_command=$remote_cmd" >>"$SUMMARY_FILE"
    echo "post_run_review_packet_summary=$REVIEW_PACKET_SUMMARY" | tee -a "$SUMMARY_FILE"
    echo "post_run_review_packet_log=$REVIEW_PACKET_LOG" | tee -a "$SUMMARY_FILE"

    set +e
    ssh "$BUILD_HOST" "$remote_cmd" >"$REVIEW_PACKET_SUMMARY" 2>"$REVIEW_PACKET_LOG"
    packet_rc=$?
    set -e

    echo "post_run_review_packet_exit_code=$packet_rc" | tee -a "$SUMMARY_FILE"
    for key in \
        packet_result \
        review_result \
        review_verdict \
        review_gap_count \
        next_result \
        next_candidate \
        next_action \
        board_review_required \
        phone_run_authorized \
        deferred_probe_listed \
        waiting_supplier_active \
        role_switch_waiting_supplier_values \
        role_switch_waiting_supplier_active \
        role_switch_device_links \
        dp_altmode_active \
        tcpm_debug_mux_host \
        tcpm_debug_pd_traffic \
        tcpm_debug_usb_comm_false \
        tcpm_debug_usb_comm_true \
        tcpc_regmap_present \
        tcpc_regmap_range_0_95 \
        power_refresh_fields_present \
        regulator_class_present \
        regulator_2_present \
        fixed_usb_vreg_paths \
        usb_power_uevent_present \
        tcpm_power_uevent_present \
        usb_voltage_current_present \
        tcpm_voltage_current_present \
        deferred_probe_detail \
        deferred_probe_chain_hint \
        deferred_probe_chain_hint_status \
        waiting_supplier_paths_detail \
        waiting_supplier_active_detail \
        role_switch_waiting_supplier_detail \
        role_switch_device_link_detail \
        device_link_detail \
        dp_altmode_detail \
        output_dir \
        summary_file
    do
        value="$(local_summary_value "$key" "$REVIEW_PACKET_SUMMARY")"
        printf 'post_run_review_packet_%s=%s\n' "$key" "${value:-missing}"
    done | tee -a "$SUMMARY_FILE"

    if [ "$packet_rc" -eq 0 ]; then
        echo "post_run_review_packet_status=ready" | tee -a "$SUMMARY_FILE"
    else
        echo "post_run_review_packet_status=blocked_or_review_needed" | tee -a "$SUMMARY_FILE"
    fi
}

wait_for_hook_sentinel() {
    local deadline=$((SECONDS + HOOK_TIMEOUT_SECONDS))

    while [ "$SECONDS" -lt "$deadline" ]; do
        if remote_file_exists "$BOOT_SENTINEL"; then
            return 0
        fi
        if ! kill -0 "$REMOTE_PID" 2>/dev/null; then
            return 1
        fi
        sleep 1
    done
    return 1
}

require_command ssh
require_command sed
require_command tee
require_command git

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOCAL_REPO="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
LOCAL_LAUNCHER_PATH="$SCRIPT_DIR/$(basename "$0")"
BLOCKER_SUMMARIZER="$SCRIPT_DIR/summarize-p-mustang-018-blocker.sh"
LOCAL_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_DIR="$LOCAL_ROOT/$STAMP"
SUMMARY_FILE="$RUN_DIR/summary.txt"
SSH_LOG="$RUN_DIR/remote-run.log"
PREFLIGHT_STATUS_FILE="$RUN_DIR/execute-preflight-status.txt"
PREFLIGHT_LOG="$RUN_DIR/execute-preflight.log"
PREFLIGHT_BLOCKER_SUMMARY="$RUN_DIR/execute-preflight-blocker-summary.txt"
PREFLIGHT_BLOCKER_LOG="$RUN_DIR/execute-preflight-blocker-summary.log"
REVIEW_PACKET_SUMMARY="$RUN_DIR/post-run-review-packet-summary.txt"
REVIEW_PACKET_LOG="$RUN_DIR/post-run-review-packet.log"
mkdir -p "$RUN_DIR"
ln -sfn "$STAMP" "$LOCAL_ROOT/latest"

REMOTE_OUTPUT_ROOT="$REMOTE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs"
REMOTE_LATEST_SUMMARY="$REMOTE_OUTPUT_ROOT/latest/summary.txt"
PREVIOUS_WRAPPER_SUMMARY="$(remote_readlink "$REMOTE_LATEST_SUMMARY")"
BOOT_SENTINEL="/tmp/p-mustang-module-bind-audit-018-fastboot-boot-done-$STAMP"
REMOTE_BASE="cd $(remote_quote "$REMOTE_REPO") && EXPOSE_BUILD_ROOT=$(remote_quote "$REMOTE_BUILD_ROOT")"
REMOTE_DRY_CMD="$REMOTE_BASE ./scripts/run-p-mustang-module-bind-audit-018.sh"
REMOTE_EXECUTE_CMD="cd $(remote_quote "$REMOTE_REPO") && rm -f $(remote_quote "$BOOT_SENTINEL") && EXPOSE_BUILD_ROOT=$(remote_quote "$REMOTE_BUILD_ROOT") POST_FASTBOOT_BOOT_HOOK_COMMAND=$(remote_quote "touch $BOOT_SENTINEL") ./scripts/run-p-mustang-module-bind-audit-018.sh --execute --attended-hub-ack"
LOCAL_GIT_HEAD="$(local_git_head)"
REMOTE_GIT_HEAD="$(remote_git_head)"
LOCAL_GIT_STATUS_COUNT="$(local_git_status_count)"
LOCAL_LAUNCHER_STATUS_COUNT="$(local_git_path_status_count "$LOCAL_LAUNCHER_PATH")"
REMOTE_GIT_STATUS_COUNT="$(remote_git_status_count)"
if [ -n "$LOCAL_GIT_HEAD" ] && [ "$LOCAL_GIT_HEAD" = "$REMOTE_GIT_HEAD" ]; then
    REMOTE_REF_STATUS=match
else
    REMOTE_REF_STATUS=mismatch
fi
REMOTE_STATUS_KEYS=(
    source_ref
    source_ref_status
    result
    gate_gap_count
    board_operator_status
    board_operator_lane
    board_operator_expires
    board_powered-hub-keyboard_lane
    board_powered-hub-keyboard_expires
    board_build-machine-adb-server_lane
    board_build-machine-adb-server_expires
    board_build-machine-fastboot_lane
    board_build-machine-fastboot_expires
    board_build-machine-usb-p-mustang_lane
    board_build-machine-usb-p-mustang_expires
    board_pixel-destructive-write_lane
    board_pixel-destructive-write_expires
    lock_build-machine-adb-server_lane
    lock_build-machine-adb-server_owner_file
    lock_build-machine-fastboot_lane
    lock_build-machine-fastboot_owner_file
    lock_build-machine-usb-p-mustang_lane
    lock_build-machine-usb-p-mustang_owner_file
    lock_pixel-destructive-write_lane
    lock_pixel-destructive-write_owner_file
    p_mustang_stock_oracle_status
    probe_init_boot_status
    probe_boot_status
    probe_boot_expected_sha256
    probe_boot_actual_sha256
    probe_boot_policy
    probe_boot_policy_status
    probe_boot_force_usb_comm_capable
    probe_boot_cmdline_append
    stock_init_boot_status
    artifact_sha256s_status
)

{
    echo "timestamp_utc=$STAMP"
    echo "execute=$EXECUTE"
    echo "build_host=$BUILD_HOST"
    echo "local_repo=$LOCAL_REPO"
    echo "local_launcher_path=$LOCAL_LAUNCHER_PATH"
    echo "local_git_head=${LOCAL_GIT_HEAD:-missing}"
    echo "local_git_status_count=${LOCAL_GIT_STATUS_COUNT:-missing}"
    echo "local_launcher_status_count=${LOCAL_LAUNCHER_STATUS_COUNT:-missing}"
    echo "remote_repo=$REMOTE_REPO"
    echo "remote_git_head=${REMOTE_GIT_HEAD:-missing}"
    echo "remote_git_status_count=${REMOTE_GIT_STATUS_COUNT:-missing}"
    echo "remote_ref_status=$REMOTE_REF_STATUS"
    echo "allow_remote_ref_mismatch=$ALLOW_REMOTE_REF_MISMATCH"
    echo "allow_remote_dirty=$ALLOW_REMOTE_DIRTY"
    echo "allow_local_launcher_dirty=$ALLOW_LOCAL_LAUNCHER_DIRTY"
    echo "remote_build_root=$REMOTE_BUILD_ROOT"
    echo "remote_output_root=$REMOTE_OUTPUT_ROOT"
    echo "remote_latest_summary=$REMOTE_LATEST_SUMMARY"
    echo "previous_wrapper_summary=$PREVIOUS_WRAPPER_SUMMARY"
    echo "blocker_summarizer=$BLOCKER_SUMMARIZER"
    echo "boot_sentinel=$BOOT_SENTINEL"
    echo "hub_dwell_seconds=$HUB_DWELL_SECONDS"
    echo "hook_timeout_seconds=$HOOK_TIMEOUT_SECONDS"
    echo "local_run_dir=$RUN_DIR"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

# @ref LLP 0134#p-mustang — attended prompts must come from a reviewed launcher, while unrelated local edits may coexist.
if [ "$EXECUTE" = yes ] && [ "${LOCAL_LAUNCHER_STATUS_COUNT:-missing}" != 0 ] && [ "$ALLOW_LOCAL_LAUNCHER_DIRTY" != yes ]; then
    append_previous_wrapper_summary_values "$PREVIOUS_WRAPPER_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
    echo "result=BLOCKED_LOCAL_LAUNCHER_DIRTY" | tee -a "$SUMMARY_FILE"
    echo "ERROR: local attended launcher has uncommitted changes; commit or revert $LOCAL_LAUNCHER_PATH before --execute." >&2
    exit 2
fi

# @ref LLP 0134#p-mustang — execute only from the reviewed/synced P-MUSTANG lane checkout.
if [ "$EXECUTE" = yes ] && [ "$REMOTE_REF_STATUS" != match ] && [ "$ALLOW_REMOTE_REF_MISMATCH" != yes ]; then
    append_previous_wrapper_summary_values "$PREVIOUS_WRAPPER_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
    echo "result=BLOCKED_REMOTE_REF_MISMATCH" | tee -a "$SUMMARY_FILE"
    echo "ERROR: remote checkout HEAD does not match local HEAD; sync $REMOTE_REPO on $BUILD_HOST before --execute." >&2
    exit 2
fi

# @ref LLP 0134#p-mustang — the remote runner checkout is the source that will touch Porcelain.
if [ "$EXECUTE" = yes ] && [ "${REMOTE_GIT_STATUS_COUNT:-missing}" != 0 ] && [ "$ALLOW_REMOTE_DIRTY" != yes ]; then
    append_previous_wrapper_summary_values "$PREVIOUS_WRAPPER_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
    echo "result=BLOCKED_REMOTE_DIRTY_CHECKOUT" | tee -a "$SUMMARY_FILE"
    echo "ERROR: remote checkout has uncommitted or untracked files; clean $REMOTE_REPO on $BUILD_HOST before --execute." >&2
    exit 2
fi

if [ "$EXECUTE" != yes ]; then
    echo "remote_dry_command=$REMOTE_DRY_CMD" >>"$SUMMARY_FILE"
    set +e
    ssh "$BUILD_HOST" "$REMOTE_DRY_CMD" >"$SSH_LOG" 2>&1
    REMOTE_RC=$?
    set -e
    RESOLVED_SUMMARY="$(remote_readlink "$REMOTE_LATEST_SUMMARY")"
    {
        echo "remote_ssh_log=$SSH_LOG"
        echo "remote_exit_code=$REMOTE_RC"
        echo "wrapper_summary=$RESOLVED_SUMMARY"
    } | tee -a "$SUMMARY_FILE"
    append_remote_summary_values "$RESOLVED_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
    if [ "$REMOTE_RC" -eq 0 ]; then
        echo "result=DRY_RUN_COMPLETE" | tee -a "$SUMMARY_FILE"
    else
        echo "result=DRY_RUN_FAILED_CHECK_LOG" | tee -a "$SUMMARY_FILE"
    fi
    exit "$REMOTE_RC"
fi

run_execute_preflight
if [ "$(local_summary_value mustang_018_attended_preflight_status "$PREFLIGHT_STATUS_FILE")" != READY_FOR_018_ATTENDED_EXECUTE ]; then
    append_previous_wrapper_summary_values "$PREVIOUS_WRAPPER_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
    echo "result=BLOCKED_REMOTE_ATTENDED_PREFLIGHT" | tee -a "$SUMMARY_FILE"
    echo "ERROR: remote attended preflight is not ready; inspect $PREFLIGHT_BLOCKER_SUMMARY." >&2
    exit 2
fi

REMOTE_OPERATOR_STATUS="$(remote_board_operator_status)"
echo "remote_board_operator_status=${REMOTE_OPERATOR_STATUS:-missing}" | tee -a "$SUMMARY_FILE"
case "${REMOTE_OPERATOR_STATUS:-missing}" in
    missing|-)
        append_previous_wrapper_summary_values "$PREVIOUS_WRAPPER_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
        echo "result=BLOCKED_REMOTE_OPERATOR_STATUS_MISSING" | tee -a "$SUMMARY_FILE"
        exit 2
        ;;
    *unavailable*|*asleep*|*no-attended-runs*)
        append_previous_wrapper_summary_values "$PREVIOUS_WRAPPER_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
        echo "result=BLOCKED_REMOTE_OPERATOR_UNAVAILABLE" | tee -a "$SUMMARY_FILE"
        exit 2
        ;;
esac

echo "remote_execute_command=$REMOTE_EXECUTE_CMD" >>"$SUMMARY_FILE"
ssh "$BUILD_HOST" "$REMOTE_EXECUTE_CMD" >"$SSH_LOG" 2>&1 &
REMOTE_PID="$!"
echo "remote_ssh_pid=$REMOTE_PID" | tee -a "$SUMMARY_FILE"
echo "remote_ssh_log=$SSH_LOG" | tee -a "$SUMMARY_FILE"

if ! wait_for_hook_sentinel; then
    set +e
    wait "$REMOTE_PID"
    REMOTE_RC=$?
    set -e
    RESOLVED_SUMMARY="$(remote_readlink "$REMOTE_LATEST_SUMMARY")"
    REMOTE_RESULT="$(remote_summary_value result "$RESOLVED_SUMMARY")"
    {
        echo "wrapper_summary=$RESOLVED_SUMMARY"
        echo "remote_exit_code=$REMOTE_RC"
        echo "remote_result=${REMOTE_RESULT:-missing}"
    } | tee -a "$SUMMARY_FILE"
    append_remote_summary_values "$RESOLVED_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
    case "${REMOTE_RESULT:-missing}" in
        BLOCKED_OPERATOR_UNAVAILABLE)
            echo "result=BLOCKED_REMOTE_OPERATOR_UNAVAILABLE" | tee -a "$SUMMARY_FILE"
            ;;
        BLOCKED_*)
            echo "result=BLOCKED_REMOTE_RUN_EXITED_BEFORE_HOOK" | tee -a "$SUMMARY_FILE"
            ;;
        *)
            echo "result=FAIL_NO_FASTBOOT_BOOT_HOOK_SENTINEL" | tee -a "$SUMMARY_FILE"
            ;;
    esac
    exit "$REMOTE_RC"
fi

echo "fastboot_boot_hook_seen=1" | tee -a "$SUMMARY_FILE"
speak 'P MUSTANG move now. Move Porcelain from the build-machine USB cable to the powered keyboard hub. Do not type. Watch the screen and keyboard LEDs. Leave it there until I say to move it back.'

sleep "$HUB_DWELL_SECONDS"
echo "hub_dwell_done=1" | tee -a "$SUMMARY_FILE"
speak 'P MUSTANG return now. Move Porcelain from the powered hub back to the build-machine USB cable for stock restore. Tell me if the screen showed text or keyboard LEDs changed.'

set +e
wait "$REMOTE_PID"
REMOTE_RC=$?
set -e

RESOLVED_SUMMARY="$(remote_readlink "$REMOTE_LATEST_SUMMARY")"
echo "wrapper_summary=$RESOLVED_SUMMARY" | tee -a "$SUMMARY_FILE"
echo "remote_exit_code=$REMOTE_RC" | tee -a "$SUMMARY_FILE"
append_remote_summary_values "$RESOLVED_SUMMARY" "${REMOTE_STATUS_KEYS[@]}"
if [ "$REMOTE_RC" -eq 0 ]; then
    echo "result=REMOTE_RUN_COMPLETE" | tee -a "$SUMMARY_FILE"
    run_remote_review_packet "$RESOLVED_SUMMARY"
else
    echo "result=REMOTE_RUN_FAILED_CHECK_LOG" | tee -a "$SUMMARY_FILE"
fi

exit "$REMOTE_RC"
