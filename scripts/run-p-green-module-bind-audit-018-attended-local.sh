#!/bin/bash
# Expose OS - local attended launcher for P-GREEN module/bind audit 018.
# @ref LLP 0134#p-green - P-GREEN phone work is claim-gated and operator-attended for hub moves.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-p-green-module-bind-audit-018-attended-local.sh [--execute] [options]

Options:
  --execute                    Start the build-machine runner and speak the
                               Green hub/restore prompts. Dry-run by default.
  --build-host HOST            SSH host for the Linux build machine.
                               Default: build-machine.
  --remote-repo PATH           Remote expose checkout.
                               Default: /home/ccheever/projects/expose-p-green-rootfs-capsule-work.
  --remote-build-root PATH     Remote EXPOSE_BUILD_ROOT.
                               Default: /home/ccheever/expose-build.
  --hub-dwell-seconds SECONDS  Time to leave Green on the powered hub after
                               fastboot boot completes before restore prompt.
                               Default: 60.
  --latest-timeout SECONDS     Wait for the wrapper latest summary.
                               Default: 180.
  --boot-timeout SECONDS       Wait for fastboot_boot_probe_done=1.
                               Default: 180.
  -h, --help                   Show this help.

This local wrapper does not create board claims or filesystem locks. The remote
P-GREEN 018 runner still enforces current P-GREEN board rows and build-machine
locks before any phone command.
EOF
}

BUILD_HOST="${BUILD_HOST:-build-machine}"
REMOTE_REPO="${REMOTE_REPO:-/home/ccheever/projects/expose-p-green-rootfs-capsule-work}"
REMOTE_BUILD_ROOT="${REMOTE_BUILD_ROOT:-/home/ccheever/expose-build}"
HUB_DWELL_SECONDS="${HUB_DWELL_SECONDS:-60}"
LATEST_TIMEOUT_SECONDS="${LATEST_TIMEOUT_SECONDS:-180}"
BOOT_TIMEOUT_SECONDS="${BOOT_TIMEOUT_SECONDS:-180}"
EXECUTE=no

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE=yes
            shift
            ;;
        --build-host)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --build-host needs a value" >&2
                exit 2
            }
            BUILD_HOST="$2"
            shift 2
            ;;
        --remote-repo)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --remote-repo needs a value" >&2
                exit 2
            }
            REMOTE_REPO="$2"
            shift 2
            ;;
        --remote-build-root)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --remote-build-root needs a value" >&2
                exit 2
            }
            REMOTE_BUILD_ROOT="$2"
            shift 2
            ;;
        --hub-dwell-seconds)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --hub-dwell-seconds needs a value" >&2
                exit 2
            }
            HUB_DWELL_SECONDS="$2"
            shift 2
            ;;
        --latest-timeout)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --latest-timeout needs a value" >&2
                exit 2
            }
            LATEST_TIMEOUT_SECONDS="$2"
            shift 2
            ;;
        --boot-timeout)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --boot-timeout needs a value" >&2
                exit 2
            }
            BOOT_TIMEOUT_SECONDS="$2"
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

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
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

remote_key_value() {
    local file="$1"
    local key="$2"

    ssh "$BUILD_HOST" "awk -F= -v key=$(remote_quote "$key") '\$1 == key { print substr(\$0, length(key) + 2); exit }' $(remote_quote "$file") 2>/dev/null | tr -d '\r'" 2>/dev/null || true
}

remote_file_exists() {
    local path="$1"

    ssh "$BUILD_HOST" "test -f $(remote_quote "$path")" >/dev/null 2>&1
}

remote_readlink() {
    local path="$1"

    ssh "$BUILD_HOST" "readlink -f $(remote_quote "$path") 2>/dev/null" 2>/dev/null | tr -d '\r' || true
}

wait_for_remote_summary() {
    local latest_summary="$1"
    local deadline=$((SECONDS + LATEST_TIMEOUT_SECONDS))
    local resolved=""

    while [ "$SECONDS" -lt "$deadline" ]; do
        resolved="$(remote_readlink "$latest_summary")"
        if [ -n "$resolved" ] &&
                [ "$resolved" != "${PREVIOUS_WRAPPER_SUMMARY:-}" ] &&
                remote_file_exists "$resolved"; then
            echo "$resolved"
            return 0
        fi
        if ! kill -0 "$REMOTE_PID" 2>/dev/null; then
            return 1
        fi
        sleep 1
    done
    return 1
}

wait_for_run_summary() {
    local wrapper_summary="$1"
    local deadline=$((SECONDS + LATEST_TIMEOUT_SECONDS))
    local run_summary=""

    while [ "$SECONDS" -lt "$deadline" ]; do
        run_summary="$(remote_key_value "$wrapper_summary" run_summary)"
        if [ -n "$run_summary" ] && remote_file_exists "$run_summary"; then
            echo "$run_summary"
            return 0
        fi
        if ! kill -0 "$REMOTE_PID" 2>/dev/null; then
            return 1
        fi
        sleep 1
    done
    return 1
}

wait_for_fastboot_boot_done() {
    local run_summary="$1"
    local deadline=$((SECONDS + BOOT_TIMEOUT_SECONDS))
    local done_value=""

    while [ "$SECONDS" -lt "$deadline" ]; do
        done_value="$(remote_key_value "$run_summary" fastboot_boot_probe_done)"
        if [ "$done_value" = "1" ]; then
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
require_command awk
require_command sed
require_command tee

LOCAL_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-attended-local"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_DIR="$LOCAL_ROOT/$STAMP"
SUMMARY_FILE="$RUN_DIR/summary.txt"
SSH_LOG="$RUN_DIR/remote-run.log"
mkdir -p "$RUN_DIR"
ln -sfn "$STAMP" "$LOCAL_ROOT/latest"

REMOTE_OUTPUT_ROOT="$REMOTE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs"
REMOTE_LATEST_SUMMARY="$REMOTE_OUTPUT_ROOT/latest/summary.txt"
PREVIOUS_WRAPPER_SUMMARY="$(remote_readlink "$REMOTE_LATEST_SUMMARY")"
REMOTE_CMD="cd $(remote_quote "$REMOTE_REPO") && EXPOSE_BUILD_ROOT=$(remote_quote "$REMOTE_BUILD_ROOT") ./scripts/run-p-green-module-bind-audit-018.sh --execute --attended-hub-ack"

{
    echo "timestamp_utc=$STAMP"
    echo "execute=$EXECUTE"
    echo "build_host=$BUILD_HOST"
    echo "remote_repo=$REMOTE_REPO"
    echo "remote_build_root=$REMOTE_BUILD_ROOT"
    echo "remote_output_root=$REMOTE_OUTPUT_ROOT"
    echo "remote_latest_summary=$REMOTE_LATEST_SUMMARY"
    echo "previous_wrapper_summary=$PREVIOUS_WRAPPER_SUMMARY"
    echo "hub_dwell_seconds=$HUB_DWELL_SECONDS"
    echo "latest_timeout_seconds=$LATEST_TIMEOUT_SECONDS"
    echo "boot_timeout_seconds=$BOOT_TIMEOUT_SECONDS"
    echo "local_run_dir=$RUN_DIR"
    echo "remote_command=$REMOTE_CMD"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

if [ "$EXECUTE" != yes ]; then
    {
        echo "dry_run=1"
        echo "next_step=claim P-GREEN board rows and locks, sync board to the remote checkout, then rerun with --execute"
    } | tee -a "$SUMMARY_FILE"
    exit 0
fi

ssh "$BUILD_HOST" "$REMOTE_CMD" >"$SSH_LOG" 2>&1 &
REMOTE_PID="$!"
echo "remote_ssh_pid=$REMOTE_PID" | tee -a "$SUMMARY_FILE"
echo "remote_ssh_log=$SSH_LOG" | tee -a "$SUMMARY_FILE"

WRAPPER_SUMMARY="$(wait_for_remote_summary "$REMOTE_LATEST_SUMMARY" || true)"
if [ -z "$WRAPPER_SUMMARY" ]; then
    echo "result=FAIL_NO_WRAPPER_SUMMARY" | tee -a "$SUMMARY_FILE"
    wait "$REMOTE_PID"
    exit 1
fi
echo "wrapper_summary=$WRAPPER_SUMMARY" | tee -a "$SUMMARY_FILE"

RUN_SUMMARY="$(wait_for_run_summary "$WRAPPER_SUMMARY" || true)"
if [ -z "$RUN_SUMMARY" ]; then
    echo "result=FAIL_NO_RUN_SUMMARY" | tee -a "$SUMMARY_FILE"
    wait "$REMOTE_PID"
    exit 1
fi
echo "run_summary=$RUN_SUMMARY" | tee -a "$SUMMARY_FILE"

if ! wait_for_fastboot_boot_done "$RUN_SUMMARY"; then
    echo "result=FAIL_NO_FASTBOOT_BOOT_DONE" | tee -a "$SUMMARY_FILE"
    wait "$REMOTE_PID"
    exit 1
fi

echo "fastboot_boot_probe_done_seen=1" | tee -a "$SUMMARY_FILE"
speak 'P GREEN move now. Move Green from the build-machine USB cable to the powered keyboard hub. Do not type. Watch the screen and keyboard LEDs. Leave it there until I say to move it back.'

sleep "$HUB_DWELL_SECONDS"
echo "hub_dwell_done=1" | tee -a "$SUMMARY_FILE"
speak 'P GREEN return now. Move Green from the powered hub back to the build-machine USB cable for stock restore. Tell me if the screen showed text or keyboard LEDs changed.'

set +e
wait "$REMOTE_PID"
REMOTE_RC=$?
set -e

echo "remote_exit_code=$REMOTE_RC" | tee -a "$SUMMARY_FILE"
if [ "$REMOTE_RC" -eq 0 ]; then
    echo "result=REMOTE_RUN_COMPLETE" | tee -a "$SUMMARY_FILE"
else
    echo "result=REMOTE_RUN_FAILED_CHECK_LOG" | tee -a "$SUMMARY_FILE"
fi

exit "$REMOTE_RC"
