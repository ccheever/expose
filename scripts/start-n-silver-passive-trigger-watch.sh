#!/bin/bash
# Expose OS - launch the N-SILVER passive-trigger watcher.
# @ref LLP 0126#build-machine-linux-usb-host - N-SILVER unattended follow-up is limited to serial-pinned passive inventory.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/start-n-silver-passive-trigger-watch.sh [options]

Starts watch-n-silver-cynthion-status.sh with a guarded status-change handler
that runs only capture-n-silver-passive-inventory.sh when N-SILVER becomes
visible on ADB or fastboot.

Options:
  --status-root DIR       Watch output directory.
  --trigger-root DIR      Passive inventory trigger output directory.
  --interval-seconds N    Seconds between polls. Default: 300.
  --max-iterations N      Number of polls before timeout. Default: 96.
  --pid-file PATH         PID file for the launched watcher.
  -h, --help              Show this help.

Exit status:
  0  Watcher launched.
  2  Bad command-line usage.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch"
TRIGGER_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger"
INTERVAL_SECONDS=300
MAX_ITERATIONS=96
PID_FILE="$STATUS_ROOT/watcher.pid"
PID_FILE_ARG_SET=no

while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-root requires a value." >&2; exit 2; }
            STATUS_ROOT="$2"
            shift 2
            ;;
        --trigger-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --trigger-root requires a value." >&2; exit 2; }
            TRIGGER_ROOT="$2"
            shift 2
            ;;
        --interval-seconds)
            [ "$#" -ge 2 ] || { echo "ERROR: --interval-seconds requires a value." >&2; exit 2; }
            INTERVAL_SECONDS="$2"
            shift 2
            ;;
        --max-iterations)
            [ "$#" -ge 2 ] || { echo "ERROR: --max-iterations requires a value." >&2; exit 2; }
            MAX_ITERATIONS="$2"
            shift 2
            ;;
        --pid-file)
            [ "$#" -ge 2 ] || { echo "ERROR: --pid-file requires a value." >&2; exit 2; }
            PID_FILE="$2"
            PID_FILE_ARG_SET=yes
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

case "$INTERVAL_SECONDS" in
    ''|*[!0-9]*)
        echo "ERROR: --interval-seconds must be a non-negative integer." >&2
        exit 2
        ;;
esac

case "$MAX_ITERATIONS" in
    ''|*[!0-9]*)
        echo "ERROR: --max-iterations must be a positive integer." >&2
        exit 2
        ;;
esac

if [ "$MAX_ITERATIONS" -le 0 ]; then
    echo "ERROR: --max-iterations must be greater than zero." >&2
    exit 2
fi

if [ "$PID_FILE_ARG_SET" = no ]; then
    PID_FILE="$STATUS_ROOT/watcher.pid"
fi

mkdir -p "$STATUS_ROOT" "$TRIGGER_ROOT" "$(dirname "$PID_FILE")"
LAUNCH_LOG="$STATUS_ROOT/launch.log"
HANDLER_COMMAND="./scripts/handle-n-silver-status-change-passive-inventory.sh --output-root $TRIGGER_ROOT"

print_existing_watcher() {
    local existing_pid="$1"

    cat <<EOF
watcher_pid=$existing_pid
already_running=yes
pid_file=$PID_FILE
status_root=$STATUS_ROOT
trigger_root=$TRIGGER_ROOT
launch_log=$LAUNCH_LOG
EOF
}

scanned_pid="$(pgrep -fa '[w]atch-n-silver-cynthion-status.sh' 2>/dev/null |
    awk -v status_root="$STATUS_ROOT" 'index($0, status_root) { print $1; exit }' || true)"
if [ -n "$scanned_pid" ]; then
    print_existing_watcher "$scanned_pid"
    exit 0
fi

if [ -f "$PID_FILE" ]; then
    existing_pid="$(tr -d '[:space:]' <"$PID_FILE" 2>/dev/null || true)"
    case "$existing_pid" in
        ''|*[!0-9]*)
            ;;
        *)
            existing_cmd="$(ps -p "$existing_pid" -o command= 2>/dev/null || true)"
            if [ -n "$existing_cmd" ] &&
                printf '%s\n' "$existing_cmd" | grep -Fq "watch-n-silver-cynthion-status.sh" &&
                printf '%s\n' "$existing_cmd" | grep -Fq "$STATUS_ROOT"; then
                print_existing_watcher "$existing_pid"
                exit 0
            fi
            ;;
    esac
fi

nohup bash -c '
    repo_root="$1"
    shift
    cd "$repo_root"
    exec "$@"
' launch-n-silver-passive-trigger "$REPO_ROOT" \
    "$REPO_ROOT/scripts/watch-n-silver-cynthion-status.sh" \
    --status-root "$STATUS_ROOT" \
    --max-iterations "$MAX_ITERATIONS" \
    --interval-seconds "$INTERVAL_SECONDS" \
    --status-change-command "$HANDLER_COMMAND" \
    >"$LAUNCH_LOG" 2>&1 < /dev/null &

watcher_pid=$!
printf '%s\n' "$watcher_pid" >"$PID_FILE"

cat <<EOF
watcher_pid=$watcher_pid
already_running=no
pid_file=$PID_FILE
status_root=$STATUS_ROOT
trigger_root=$TRIGGER_ROOT
launch_log=$LAUNCH_LOG
EOF
