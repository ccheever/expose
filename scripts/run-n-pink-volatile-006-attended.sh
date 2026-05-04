#!/bin/bash
# Expose OS - guarded attended runner for N-PINK volatile installed-boot artifacts.
# @ref LLP 0134#n-pink - Pink phone work is serial-pinned, attended, and claim-gated.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-n-pink-volatile-006-attended.sh [--execute] [options]

Options:
  --execute                 Actually start the Windows drill and use say(1).
                            Without this flag, print the planned command only.
  --windows-ssh TARGET      Windows bench SSH target.
                            Default: cchee@100.85.26.90.
  --fastboot-wait SECONDS   Fastboot wait for the Windows wrapper.
                            Default: 600.
  --adb-wait SECONDS        ADB wait for the Windows wrapper restore phase.
                            Default: 300.
  --restore-prompt SECONDS  Delay after the move prompt before the restore
                            reminder is spoken.
                            Default: 390.
  -h, --help                Show this help.

This script requires current N-PINK filesystem locks for:
  operator
  windows-bench-usb
  sacrificial-installed-boot
  powered-hub-keyboard
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
LOCK_ROOT="${LOCK_ROOT:-$HOME/.expose/d6-fleet/locks}"

EXECUTE=no
WINDOWS_SSH="${WINDOWS_SSH:-cchee@100.85.26.90}"
FASTBOOT_WAIT=600
ADB_WAIT=300
RESTORE_PROMPT_SECONDS=390

SERIAL="003163628001520"
LABEL="${N_PINK_ATTENDED_LABEL:-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006}"
EXPECTED_SHA="${N_PINK_ATTENDED_SHA256:-5209c3c7079bdff2c745e8c1530e3818211c1bbbfa0b18be882966cf717a6074}"
WINDOWS_SCRIPT="C:\\Users\\cchee\\projects\\expose\\scripts\\run-nothing-phone-persistent-boot-a-handoff-drill.ps1"
WINDOWS_IMAGE="${N_PINK_ATTENDED_WINDOWS_IMAGE:-C:\\Users\\cchee\\projects\\expose\\roms-etc\\nothing-probe-inbox\\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-006\\boot.img}"
CAPSULE="${N_PINK_ATTENDED_CAPSULE:-docs/d6-fleet/runs/20260504T095245Z-n-pink-volatile-sgm-usbclosure-displayfallback-006-run-capsule.md}"
RUN_ROOT_SLUG="${N_PINK_ATTENDED_RUN_ROOT_SLUG:-n-pink-volatile-006-attended}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE=yes
            shift
            ;;
        --windows-ssh)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --windows-ssh needs a value" >&2
                exit 2
            }
            WINDOWS_SSH="$2"
            shift 2
            ;;
        --fastboot-wait)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --fastboot-wait needs a value" >&2
                exit 2
            }
            FASTBOOT_WAIT="$2"
            shift 2
            ;;
        --adb-wait)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --adb-wait needs a value" >&2
                exit 2
            }
            ADB_WAIT="$2"
            shift 2
            ;;
        --restore-prompt)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --restore-prompt needs a value" >&2
                exit 2
            }
            RESTORE_PROMPT_SECONDS="$2"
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

die() {
    echo "ERROR: $*" >&2
    exit 1
}

field_from_file() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

lock_text() {
    local resource="$1"
    local path="$LOCK_ROOT/$resource.lock"

    if [ -f "$path" ]; then
        cat "$path"
        return 0
    fi
    if [ -f "$path/owner" ]; then
        cat "$path/owner"
        return 0
    fi
    return 1
}

require_n_pink_lock() {
    local resource="$1"
    local text

    text="$(lock_text "$resource" 2>/dev/null || true)"
    [ -n "$text" ] || die "missing filesystem lock for $resource under $LOCK_ROOT"
    printf '%s\n' "$text" | grep -Eq '(^holder=Codex N-PINK$|^holder: Codex N-PINK$|Codex N-PINK)' ||
        die "$resource lock is not held by Codex N-PINK"
    printf '%s\n' "$text" | grep -Eq '(^lane=N-PINK$|^lane: N-PINK$|N-PINK)' ||
        die "$resource lock is not for lane N-PINK"
}

windows_test_path() {
    local path="$1"
    local script encoded

    script="\$ErrorActionPreference = 'Stop'; if (Test-Path -LiteralPath '$path') { 'yes' } else { 'no' }"
    encoded="$(printf '%s' "$script" | iconv -f UTF-8 -t UTF-16LE | base64 | tr -d '\n')"
    ssh "$WINDOWS_SSH" powershell -NoProfile -EncodedCommand "$encoded" 2>/dev/null | tr -d '\r' | tail -1
}

print_plan() {
    cat <<EOF
execute=$EXECUTE
serial=$SERIAL
label=$LABEL
expected_sha256=$EXPECTED_SHA
windows_ssh=$WINDOWS_SSH
capsule=$CAPSULE
windows_script=$WINDOWS_SCRIPT
windows_image=$WINDOWS_IMAGE
fastboot_wait_seconds=$FASTBOOT_WAIT
adb_wait_seconds=$ADB_WAIT
restore_prompt_seconds=$RESTORE_PROMPT_SECONDS
EOF
}

print_plan

if [ "$EXECUTE" != yes ]; then
    cat <<'EOF'
dry_run=1
next_step=claim required resources and rerun with --execute
EOF
    exit 0
fi

require_n_pink_lock operator
require_n_pink_lock windows-bench-usb
require_n_pink_lock sacrificial-installed-boot
require_n_pink_lock powered-hub-keyboard

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/$RUN_ROOT_SLUG/$STAMP"
mkdir -p "$RUN_ROOT"

STATUS_FILE="$RUN_ROOT/preflight-status.txt"
N_PINK_VOLATILE_LABEL="$LABEL" \
N_PINK_VOLATILE_SHA256="$EXPECTED_SHA" \
N_PINK_WINDOWS_VOLATILE_PATH="$WINDOWS_IMAGE" \
    "$REPO_ROOT/scripts/check-n-pink-lane-status.sh" --check-windows --status-file "$STATUS_FILE" >"$RUN_ROOT/preflight-output.txt"

windows_sha="$(field_from_file windows_volatile_sha256 "$STATUS_FILE")"
windows_pollers="$(field_from_file windows_poller_count "$STATUS_FILE")"
local_pollers="$(field_from_file local_poller_count "$STATUS_FILE")"

[ "$windows_sha" = "$EXPECTED_SHA" ] || die "Windows staged SHA mismatch: $windows_sha"
[ "${windows_pollers:-0}" = "0" ] || die "Windows pollers are active: $windows_pollers"
[ "${local_pollers:-0}" = "0" ] || die "local pollers are active: $local_pollers"

say 'N PINK run starting. Keep Pink on the Windows cable for now. I will say when to move it to the powered keyboard hub.'

WINDOWS_LOG="$RUN_ROOT/windows-drill.log"
set +e
ssh "$WINDOWS_SSH" powershell -NoProfile -ExecutionPolicy Bypass -File "$WINDOWS_SCRIPT" \
    -Serial "$SERIAL" \
    -Label "$LABEL" \
    -ProbeImage "$WINDOWS_IMAGE" \
    -ExpectedProbeSha256 "$EXPECTED_SHA" \
    -ExpectedProbeResult Fastboot \
    -FastbootWaitSeconds "$FASTBOOT_WAIT" \
    -AdbWaitSeconds "$ADB_WAIT" >"$WINDOWS_LOG" 2>&1 &
windows_pid=$!
set -e

output_dir=""
for _ in $(seq 1 120); do
    output_dir="$(field_from_file output_dir "$WINDOWS_LOG" | tail -1)"
    [ -n "$output_dir" ] && break
    if ! kill -0 "$windows_pid" 2>/dev/null; then
        wait "$windows_pid"
        die "Windows drill exited before reporting output_dir; see $WINDOWS_LOG"
    fi
    sleep 1
done

[ -n "$output_dir" ] || die "timed out waiting for Windows output_dir; see $WINDOWS_LOG"
printf 'windows_output_dir=%s\n' "$output_dir" | tee "$RUN_ROOT/runner-summary.txt"

reboot_marker="$output_dir\\fastboot-reboot-after-probe.txt"
move_said=no
for _ in $(seq 1 240); do
    if [ "$(windows_test_path "$reboot_marker")" = yes ]; then
        say 'N PINK move now. Move Pink from the Windows cable to the powered keyboard hub. Watch the screen. A brief E X P O S E D 3 D R M primer may appear; keep watching. If you see E X P O S E D 6 SHELL, type STATUS enter, MARK PINKD6 enter, READMARK enter, DONE enter. After DONE, move Pink back to the Windows cable.'
        move_said=yes
        break
    fi
    if ! kill -0 "$windows_pid" 2>/dev/null; then
        wait "$windows_pid"
        die "Windows drill exited before probe reboot marker; see $WINDOWS_LOG"
    fi
    sleep 1
done

[ "$move_said" = yes ] || die "timed out waiting for probe reboot marker: $reboot_marker"

(
    sleep "$RESTORE_PROMPT_SECONDS"
    say 'N PINK restore window. If you are not actively typing in the D6 shell, move Pink back from the powered hub to the Windows cable now, and tell me what the screen showed.'
) &
restore_prompt_pid=$!

set +e
wait "$windows_pid"
windows_rc=$?
set -e

if kill -0 "$restore_prompt_pid" 2>/dev/null; then
    kill "$restore_prompt_pid" 2>/dev/null || true
fi

printf 'windows_drill_exit_code=%s\n' "$windows_rc" | tee -a "$RUN_ROOT/runner-summary.txt"
printf 'windows_drill_log=%s\n' "$WINDOWS_LOG" | tee -a "$RUN_ROOT/runner-summary.txt"

exit "$windows_rc"
