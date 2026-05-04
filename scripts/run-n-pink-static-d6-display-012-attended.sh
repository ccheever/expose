#!/bin/bash
# Expose OS - guarded attended runner for the N-PINK static D6 display discriminator.
# @ref LLP 0134#n-pink - Pink installed-boot phone work is serial-pinned, attended, and claim-gated.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-n-pink-static-d6-display-012-attended.sh [--execute] [options]

Options:
  --execute                 Actually start the Windows drill and use say(1).
                            Without this flag, print the planned command only.
  --windows-ssh TARGET      Windows bench SSH target.
                            Default: cchee@100.85.26.90.
  --fastboot-wait SECONDS   Fastboot wait for the Windows wrapper.
                            Default: 600.
  --adb-wait SECONDS        ADB wait for the Windows wrapper restore phase.
                            Default: 300.
  --restore-prompt SECONDS  Delay after the display-window prompt before the
                            restore reminder is spoken.
                            Default: 330.
  -h, --help                Show this help.

This script requires current N-PINK filesystem locks for:
  operator
  windows-bench-usb
  sacrificial-installed-boot

The same resources must also be claimed by Codex N-PINK in
docs/d6-fleet/board.md before --execute will proceed.

It intentionally does not require powered-hub-keyboard. Pink should stay on the
Windows cable for this static display discriminator.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
LOCK_ROOT="${LOCK_ROOT:-$HOME/.expose/d6-fleet/locks}"
BOARD_FILE="$REPO_ROOT/docs/d6-fleet/board.md"

EXECUTE=no
WINDOWS_SSH="${WINDOWS_SSH:-cchee@100.85.26.90}"
FASTBOOT_WAIT=600
ADB_WAIT=300
RESTORE_PROMPT_SECONDS=330

SERIAL="003163628001520"
LABEL="n-pink-static-d6-display-discriminator-012"
EXPECTED_SHA="415983f222fb5c4da75a3266f914d336d2203bfdd2a2060be8ce6c5a9224e5b8"
WINDOWS_SCRIPT="C:\\Users\\cchee\\projects\\expose\\scripts\\run-nothing-phone-persistent-boot-a-handoff-drill.ps1"
WINDOWS_IMAGE="C:\\Users\\cchee\\projects\\expose\\roms-etc\\nothing-probe-inbox\\bootimg-d6-pink-current-rm69260-static-d6-display-discriminator-012\\boot.img"
CAPSULE="docs/d6-fleet/runs/20260504T201252Z-n-pink-static-d6-display-discriminator-012-run-capsule.md"
RUN_ROOT_SLUG="n-pink-static-d6-display-012-attended"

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

lock_field() {
    local key="$1"
    local text="$2"

    printf '%s\n' "$text" |
        awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' |
        tr -d '\r'
}

require_unexpired_claim() {
    local resource="$1"
    local claim_kind="$2"
    local expires="$3"
    local now

    [ -n "$expires" ] || die "$resource $claim_kind claim has no expiry"
    [ "$expires" != "-" ] || die "$resource $claim_kind claim has no concrete expiry"
    now="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    [[ "$expires" > "$now" ]] || die "$resource $claim_kind claim expired at $expires"
}

require_n_pink_lock() {
    local resource="$1"
    local text expires

    text="$(lock_text "$resource" 2>/dev/null || true)"
    [ -n "$text" ] || die "missing filesystem lock for $resource under $LOCK_ROOT"
    printf '%s\n' "$text" | grep -Eq '(^holder=Codex N-PINK$|^holder: Codex N-PINK$|Codex N-PINK)' ||
        die "$resource lock is not held by Codex N-PINK"
    printf '%s\n' "$text" | grep -Eq '(^lane=N-PINK$|^lane: N-PINK$|N-PINK)' ||
        die "$resource lock is not for lane N-PINK"
    expires="$(lock_field expires "$text")"
    require_unexpired_claim "$resource" filesystem-lock "$expires"
}

board_claim_row() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim(s) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", s)
            return s
        }
        trim($2) == resource {
            print trim($3) "\t" trim($4) "\t" trim($5) "\t" trim($0)
            exit
        }
    ' "$BOARD_FILE"
}

require_n_pink_board_claim() {
    local resource="$1"
    local row holder lane expires

    [ -f "$BOARD_FILE" ] || die "missing board file: $BOARD_FILE"
    row="$(board_claim_row "$resource")"
    [ -n "$row" ] || die "missing board claim row for $resource"
    holder="$(printf '%s\n' "$row" | awk -F'\t' '{ print $1 }')"
    lane="$(printf '%s\n' "$row" | awk -F'\t' '{ print $2 }')"
    expires="$(printf '%s\n' "$row" | awk -F'\t' '{ print $3 }')"
    [ "$holder" = "Codex N-PINK" ] || die "$resource board claim holder is $holder, not Codex N-PINK"
    [ "$lane" = "N-PINK" ] || die "$resource board claim lane is $lane, not N-PINK"
    require_unexpired_claim "$resource" board "$expires"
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
require_n_pink_board_claim operator
require_n_pink_board_claim windows-bench-usb
require_n_pink_board_claim sacrificial-installed-boot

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

say 'N PINK static display run starting. Keep Pink on the Windows cable and watch the screen. I will call out the display window.'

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
display_said=no
for _ in $(seq 1 240); do
    if [ "$(windows_test_path "$reboot_marker")" = yes ]; then
        say 'N PINK display window now. Keep Pink on the Windows cable. Watch for E X P O S E D 6 SHELL and PINK DISPLAY, then tell me exactly what the screen shows.'
        display_said=yes
        break
    fi
    if ! kill -0 "$windows_pid" 2>/dev/null; then
        wait "$windows_pid"
        die "Windows drill exited before probe reboot marker; see $WINDOWS_LOG"
    fi
    sleep 1
done

[ "$display_said" = yes ] || die "timed out waiting for probe reboot marker: $reboot_marker"

(
    sleep "$RESTORE_PROMPT_SECONDS"
    say 'N PINK restore window. Keep Pink on the Windows cable. Tell me whether it ever showed E X P O S E D 6 SHELL or PINK DISPLAY.'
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
