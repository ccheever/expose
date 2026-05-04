#!/bin/bash
# Expose OS - launch the host-only N-PINK volatile evidence watcher.
# @ref LLP 0134#n-pink - Pink phone work remains attended; this only watches retained host evidence.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/launch-n-pink-volatile-evidence-watch.sh [options]

Launches scripts/watch-n-pink-lane-status.sh with the N-PINK volatile keyboard
evidence collector wired as its status-change hook. The watcher polls the
Windows bench for retained drill/zip evidence only; it does not run adb,
fastboot, flash, reboot, service tooling, or any phone probe.

Options:
  --foreground           Run the watcher in the foreground instead of screen.
  --dry-run              Write launch files and print the command, but do not
                         start the watcher.
  --force                Allow launch even if a matching screen session exists.
  --session-name NAME    screen session name.
                         Default: npink-$N_PINK_VOLATILE_LABEL-watch-$STAMP,
                         with unsafe characters replaced.
  --status-root DIR      Watch output root.
                         Default: $EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-status-watch.
  --launch-root DIR      Launch log/root directory.
                         Default: $EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-status-watch-launches.
  --collector-log PATH   Collector/reviewer append log.
                         Default: $EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-evidence/auto-collector-$STAMP.log.
  --interval-seconds N   Seconds between polls. Default: 300.
  --max-iterations N     Number of polls before timeout. Default: 96.
  --windows-ssh TARGET   SSH target for the Windows bench.
                         Default: cchee@100.85.26.90.
  -h, --help             Show this help.

Exit status:
  0  Watcher launched, foreground watcher completed, or dry-run succeeded.
  1  Missing local command or duplicate watcher.
  2  Bad command-line usage.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-status-watch"
LAUNCH_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-status-watch-launches"
COLLECTOR_LOG="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-evidence/auto-collector-$STAMP.log"
INTERVAL_SECONDS=300
MAX_ITERATIONS=96
WINDOWS_SSH="${WINDOWS_SSH:-cchee@100.85.26.90}"
VOLATILE_LABEL="${N_PINK_VOLATILE_LABEL:-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010}"
VOLATILE_SHA="${N_PINK_VOLATILE_SHA256:-4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8}"
WINDOWS_VOLATILE_PATH="${N_PINK_WINDOWS_VOLATILE_PATH:-C:\\Users\\cchee\\projects\\expose\\roms-etc\\nothing-probe-inbox\\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010\\boot.img}"
VOLATILE_SESSION_SLUG="$(printf '%s' "$VOLATILE_LABEL" | tr -c 'A-Za-z0-9_-' '-' | cut -c1-80)"
SESSION_NAME="npink-$VOLATILE_SESSION_SLUG-watch-$STAMP"
FOREGROUND=no
DRY_RUN=no
FORCE=no

while [ "$#" -gt 0 ]; do
    case "$1" in
        --foreground)
            FOREGROUND=yes
            shift
            ;;
        --dry-run)
            DRY_RUN=yes
            shift
            ;;
        --force)
            FORCE=yes
            shift
            ;;
        --session-name)
            [ "$#" -ge 2 ] || { echo "ERROR: --session-name requires a value." >&2; exit 2; }
            SESSION_NAME="$2"
            shift 2
            ;;
        --status-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-root requires a value." >&2; exit 2; }
            STATUS_ROOT="$2"
            shift 2
            ;;
        --launch-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --launch-root requires a value." >&2; exit 2; }
            LAUNCH_ROOT="$2"
            shift 2
            ;;
        --collector-log)
            [ "$#" -ge 2 ] || { echo "ERROR: --collector-log requires a value." >&2; exit 2; }
            COLLECTOR_LOG="$2"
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
        --windows-ssh)
            [ "$#" -ge 2 ] || { echo "ERROR: --windows-ssh requires a value." >&2; exit 2; }
            WINDOWS_SSH="$2"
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

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

shell_quote() {
    printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"
}

matching_screen_sessions() {
    if ! command -v screen >/dev/null 2>&1; then
        return 0
    fi

    screen -ls 2>/dev/null |
        awk -v slug="$VOLATILE_SESSION_SLUG" '
            /npink-volatile-002-watch|n-pink-volatile-002-watch|npink-volatile-sgm-003-watch|n-pink-volatile-sgm-003-watch/ { print; next }
            index($0, slug) { print }
        '
}

require_command awk
require_command git
require_command sed
require_command sh

WATCH_SCRIPT="$REPO_ROOT/scripts/watch-n-pink-lane-status.sh"
COLLECT_SCRIPT="$REPO_ROOT/scripts/collect-n-pink-volatile-keyboard-evidence.sh"
INTAKE_SCRIPT="$REPO_ROOT/scripts/intake-n-pink-volatile-keyboard-result.sh"
if [ ! -x "$WATCH_SCRIPT" ]; then
    echo "ERROR: Missing executable watcher: $WATCH_SCRIPT" >&2
    exit 1
fi
if [ ! -x "$COLLECT_SCRIPT" ]; then
    echo "ERROR: Missing executable collector: $COLLECT_SCRIPT" >&2
    exit 1
fi
if [ ! -x "$INTAKE_SCRIPT" ]; then
    echo "ERROR: Missing executable intake script: $INTAKE_SCRIPT" >&2
    exit 1
fi

if [ "$FOREGROUND" = no ] && [ "$DRY_RUN" = no ]; then
    require_command screen
fi

existing_sessions="$(matching_screen_sessions || true)"
if [ "$FOREGROUND" = no ] && [ "$DRY_RUN" = no ] && [ "$FORCE" = no ] && [ -n "$existing_sessions" ]; then
    echo "ERROR: Matching N-PINK volatile watcher already exists. Use --force to allow another." >&2
    printf '%s\n' "$existing_sessions" >&2
    exit 1
fi

mkdir -p "$STATUS_ROOT" "$LAUNCH_ROOT" "$(dirname "$COLLECTOR_LOG")"

HOOK_SCRIPT="$LAUNCH_ROOT/$STAMP-$VOLATILE_SESSION_SLUG-collector-hook.sh"
COMMAND_FILE="$LAUNCH_ROOT/$STAMP-$VOLATILE_SESSION_SLUG-watch-command.sh"
LAUNCH_LOG="$LAUNCH_ROOT/$STAMP-$VOLATILE_SESSION_SLUG-evidence-watch.log"
SUMMARY_FILE="$LAUNCH_ROOT/$STAMP-$VOLATILE_SESSION_SLUG-evidence-watch-summary.txt"

{
    echo "#!/bin/sh"
    echo "set -u"
    printf 'cd %s\n' "$(shell_quote "$REPO_ROOT")"
    printf 'export N_PINK_VOLATILE_LABEL=%s\n' "$(shell_quote "$VOLATILE_LABEL")"
    printf 'export N_PINK_VOLATILE_SHA256=%s\n' "$(shell_quote "$VOLATILE_SHA")"
    printf 'export N_PINK_WINDOWS_VOLATILE_PATH=%s\n' "$(shell_quote "$WINDOWS_VOLATILE_PATH")"
    printf 'collector_log=%s\n' "$(shell_quote "$COLLECTOR_LOG")"
    echo 'scripts/collect-n-pink-volatile-keyboard-evidence.sh --review >>"$collector_log" 2>&1'
    echo 'collector_rc=$?'
    echo 'latest_summary="$(find "${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/firmware/nothing-4a-pro/n-pink-volatile-evidence" -mindepth 2 -maxdepth 2 -type f -name summary.txt 2>/dev/null | sort | tail -1)"'
    echo 'if [ -n "$latest_summary" ]; then'
    echo '    scripts/intake-n-pink-volatile-keyboard-result.sh --collector-summary "$latest_summary" >>"$collector_log" 2>&1'
    echo 'fi'
    echo 'exit "$collector_rc"'
} >"$HOOK_SCRIPT"
chmod +x "$HOOK_SCRIPT"

HOOK_COMMAND="sh $(shell_quote "$HOOK_SCRIPT")"

{
    echo "#!/bin/sh"
    echo "set -eu"
    printf 'export N_PINK_VOLATILE_LABEL=%s\n' "$(shell_quote "$VOLATILE_LABEL")"
    printf 'export N_PINK_VOLATILE_SHA256=%s\n' "$(shell_quote "$VOLATILE_SHA")"
    printf 'export N_PINK_WINDOWS_VOLATILE_PATH=%s\n' "$(shell_quote "$WINDOWS_VOLATILE_PATH")"
    printf 'exec %s \\\n' "$(shell_quote "$WATCH_SCRIPT")"
    printf '  --status-root \\\n'
    printf '  %s \\\n' "$(shell_quote "$STATUS_ROOT")"
    printf '  --interval-seconds %s \\\n' "$INTERVAL_SECONDS"
    printf '  --max-iterations %s \\\n' "$MAX_ITERATIONS"
    printf '  --windows-ssh %s \\\n' "$(shell_quote "$WINDOWS_SSH")"
    printf '  --status-change-command %s\n' "$(shell_quote "$HOOK_COMMAND")"
} >"$COMMAND_FILE"
chmod +x "$COMMAND_FILE"

{
    echo "timestamp_utc=$STAMP"
    echo "repo_root=$REPO_ROOT"
    echo "status_root=$STATUS_ROOT"
    echo "launch_root=$LAUNCH_ROOT"
    echo "launch_log=$LAUNCH_LOG"
    echo "collector_log=$COLLECTOR_LOG"
    echo "hook_script=$HOOK_SCRIPT"
    echo "command_file=$COMMAND_FILE"
    echo "session_name=$SESSION_NAME"
    echo "volatile_label=$VOLATILE_LABEL"
    echo "volatile_sha256=$VOLATILE_SHA"
    echo "windows_volatile_path=$WINDOWS_VOLATILE_PATH"
    echo "foreground=$FOREGROUND"
    echo "dry_run=$DRY_RUN"
    echo "force=$FORCE"
    echo "interval_seconds=$INTERVAL_SECONDS"
    echo "max_iterations=$MAX_ITERATIONS"
    echo "windows_ssh=$WINDOWS_SSH"
    echo "existing_matching_sessions=${existing_sessions:-none}"
} >"$SUMMARY_FILE"

printf 'summary_file=%s\n' "$SUMMARY_FILE"
printf 'command_file=%s\n' "$COMMAND_FILE"
printf 'collector_log=%s\n' "$COLLECTOR_LOG"

if [ "$DRY_RUN" = yes ]; then
    echo "launch_result=DRY_RUN" >>"$SUMMARY_FILE"
    printf 'launch_result=DRY_RUN\n'
    exit 0
fi

if [ "$FOREGROUND" = yes ]; then
    echo "launch_result=FOREGROUND" >>"$SUMMARY_FILE"
    exec "$COMMAND_FILE"
fi

screen -dmS "$SESSION_NAME" sh -c "exec $(shell_quote "$COMMAND_FILE") >>$(shell_quote "$LAUNCH_LOG") 2>&1"

{
    echo "screen_session=$SESSION_NAME"
    echo "launch_result=SCREEN_STARTED"
} >>"$SUMMARY_FILE"

printf 'screen_session=%s\n' "$SESSION_NAME"
printf 'launch_log=%s\n' "$LAUNCH_LOG"
printf 'launch_result=SCREEN_STARTED\n'
