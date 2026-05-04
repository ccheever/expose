#!/bin/bash
# Expose OS - read-only N-PINK lane status checker.
# @ref LLP 0134#n-pink - Pink is the sacrificial Nothing installed-boot lane; phone work remains attended.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-n-pink-lane-status.sh [options]

Options:
  --status-file PATH       Write key=value status to PATH.
  --check-windows          Also check the Windows staged volatile image hash,
                           Windows process list, and matching run evidence.
                           This runs no adb/fastboot command, flash, reboot,
                           or probe.
  --windows-ssh TARGET     SSH target for the Windows bench.
                           Default: cchee@100.85.26.90.
  -h, --help               Show this help.

Environment:
  EXPOSE_BUILD_ROOT        Defaults to $HOME/expose-build.
  N_PINK_VOLATILE_LABEL    Override the staged attended label to check.
  N_PINK_VOLATILE_SHA256   Override the expected staged image SHA-256.
  N_PINK_WINDOWS_VOLATILE_PATH
                           Override the Windows staged boot.img path.
  N_PINK_VOLATILE_CAPSULE  Override the next attended capsule path.
  N_PINK_NEXT_ATTENDED_COMMANDS
                           Override the expected operator/keyboard commands.
  N_PINK_READY_LANE_STATUS Override the no-blocker lane_status.

Exit status:
  0  Status was written. The lane may still be blocked; inspect lane_status.
  1  A required local file or command is missing.
  2  Bad command-line usage.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-status"
STATUS_FILE=""
CHECK_WINDOWS=no
WINDOWS_SSH="${WINDOWS_SSH:-cchee@100.85.26.90}"

N_PINK_SERIAL="003163628001520"
EXPECTED_PRODUCT="FroggerPro"
VOLATILE_LABEL="${N_PINK_VOLATILE_LABEL:-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010}"
VOLATILE_SHA="${N_PINK_VOLATILE_SHA256:-4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8}"
METADATA_SHA="ba15ce3dd3ecce45663b8942a98f8f6b5e435f4d7f920758fbb24a807f03dbc1"
WINDOWS_VOLATILE_PATH="${N_PINK_WINDOWS_VOLATILE_PATH:-C:\\Users\\cchee\\projects\\expose\\roms-etc\\nothing-probe-inbox\\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010\\boot.img}"

VOLATILE_CAPSULE_DEFAULT="docs/d6-fleet/runs/20260504T111700Z-n-pink-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010-run-capsule.md"
NEXT_ATTENDED_COMMANDS_DEFAULT="STATUS;MARK PINKD6;READMARK;DONE"
READY_LANE_STATUS_DEFAULT="BLOCKED_OPERATOR_ATTENDED_KEYBOARD"
if [ "$VOLATILE_LABEL" = "n-pink-static-d6-display-discriminator-012" ]; then
    VOLATILE_CAPSULE_DEFAULT="docs/d6-fleet/runs/20260504T201252Z-n-pink-static-d6-display-discriminator-012-run-capsule.md"
    NEXT_ATTENDED_COMMANDS_DEFAULT="STATIC_DISPLAY_ONLY;WATCH_EXPOSE_D6_SHELL;WATCH_PINK_DISPLAY"
    READY_LANE_STATUS_DEFAULT="BLOCKED_OPERATOR_ATTENDED_STATIC_DISPLAY"
fi

VOLATILE_CAPSULE="${N_PINK_VOLATILE_CAPSULE:-$VOLATILE_CAPSULE_DEFAULT}"
NEXT_ATTENDED_COMMANDS="${N_PINK_NEXT_ATTENDED_COMMANDS:-$NEXT_ATTENDED_COMMANDS_DEFAULT}"
READY_LANE_STATUS="${N_PINK_READY_LANE_STATUS:-$READY_LANE_STATUS_DEFAULT}"
DESTRUCTIVE_CAPSULE="docs/d6-fleet/runs/20260504T113357Z-n-pink-metadata-rootfs-brightness-011-destructive-capsule.md"
AUDITOR_SCRIPT="scripts/audit-n-pink-d6-completion.sh"
ROOTFS_REVIEWER="scripts/review-nothing-d6-metadata-rootfs-bundle.sh"
METADATA_COLLECTOR="scripts/collect-nothing-d6-metadata-rootfs-evidence.sh"
LANE_FILE="docs/d6-fleet/lanes/n-pink.md"
BOARD_FILE="docs/d6-fleet/board.md"
ROOTFS_DECISION="docs/nothing-rootfs-target-decision.md"
DECISIONS_FILE="docs/d6-fleet/decisions.md"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-file)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --status-file needs a value" >&2
                exit 2
            }
            STATUS_FILE="$2"
            shift 2
            ;;
        --check-windows)
            CHECK_WINDOWS=yes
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

if [ -z "$STATUS_FILE" ]; then
    STATUS_FILE="$STATUS_ROOT/n-pink-status-$STAMP.txt"
fi
STATUS_DIR="$(dirname "$STATUS_FILE")"
LOG_DIR="$STATUS_DIR/logs-$STAMP"
mkdir -p "$LOG_DIR"

: >"$STATUS_FILE"

write_status() {
    printf '%s=%s\n' "$1" "$2" >>"$STATUS_FILE"
}

run_capture() {
    local label="$1"
    shift
    local log="$LOG_DIR/$label.log"

    set +e
    "$@" >"$log" 2>&1
    local rc=$?
    set -e
    write_status "${label}_exit_code" "$rc"
    write_status "${label}_log" "$log"
    return 0
}

require_path() {
    local label="$1"
    local path="$2"

    if [ -e "$REPO_ROOT/$path" ]; then
        write_status "${label}_present" yes
    else
        write_status "${label}_present" no
        MISSING_REQUIRED=yes
    fi
}

field_from_file() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

local_poller_count() {
    ps -axo pid=,ppid=,pgid=,command= |
        awk -v serial="$N_PINK_SERIAL" -v label="$VOLATILE_LABEL" '
            (index($0, serial) || index($0, label) || /n-pink-current-keyboard-shell/) &&
            $0 !~ /check-n-pink-lane-status/ &&
            $0 !~ /watch-n-pink-lane-status/ &&
            $0 !~ /launch-n-pink-volatile-evidence-watch/ &&
            $0 !~ /collect-n-pink-volatile-keyboard-evidence/ &&
            $0 !~ /intake-n-pink-volatile-keyboard-result/ &&
            $0 !~ /n-pink-status-watch/ &&
            $0 !~ /awk/ {
                count += 1
            }
            END { print count + 0 }
        '
}

windows_probe_check() {
    local encoded
    local ps_script

    ps_script="$(cat <<'PS'
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$path = "__WINDOWS_VOLATILE_PATH__"
$label = "__VOLATILE_LABEL__"

if (Test-Path -LiteralPath $path) {
    $item = Get-Item -LiteralPath $path
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant()
    "windows_volatile_exists=yes"
    "windows_volatile_sha256=$hash"
    "windows_volatile_bytes=$($item.Length)"
} else {
    "windows_volatile_exists=no"
}

$pattern = "003163628001520|fastboot devices|adb.*get-state|run-nothing-phone-persistent"
$procs = @(Get-CimInstance Win32_Process | Where-Object {
    $_.ProcessId -ne $PID -and $_.CommandLine -match $pattern
})
"windows_poller_count=$($procs.Count)"
$procs | ForEach-Object {
    "windows_poller=$($_.ProcessId):$($_.CommandLine)"
}

$drillRoot = "C:\Users\cchee\projects\expose\roms-etc\nothing-persistent-boot-drills"
$drills = @()
if (Test-Path -LiteralPath $drillRoot) {
    $drills = @(Get-ChildItem -LiteralPath $drillRoot -Directory |
        Where-Object { $_.Name -like "*$label*" } |
        Sort-Object LastWriteTimeUtc -Descending)
}
"windows_volatile_drill_count=$($drills.Count)"
if ($drills.Count -gt 0) {
    $latestDrill = $drills[0]
    "windows_volatile_latest_drill=$($latestDrill.FullName)"
    "windows_volatile_latest_drill_utc=$($latestDrill.LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
}

$zipRoot = "C:\Users\cchee\projects\expose\roms-etc\nothing-windows-evidence-zips"
$zips = @()
if (Test-Path -LiteralPath $zipRoot) {
    $zips = @(Get-ChildItem -LiteralPath $zipRoot -File |
        Where-Object { $_.Name -like "*$label*" } |
        Sort-Object LastWriteTimeUtc -Descending)
}
"windows_volatile_zip_count=$($zips.Count)"
if ($zips.Count -gt 0) {
    $latestZip = $zips[0]
    $latestZipHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $latestZip.FullName).Hash.ToLowerInvariant()
    "windows_volatile_latest_zip=$($latestZip.FullName)"
    "windows_volatile_latest_zip_utc=$($latestZip.LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
    "windows_volatile_latest_zip_sha256=$latestZipHash"
}
PS
)"
    ps_script="${ps_script//__WINDOWS_VOLATILE_PATH__/$WINDOWS_VOLATILE_PATH}"
    ps_script="${ps_script//__VOLATILE_LABEL__/$VOLATILE_LABEL}"

    encoded="$(printf '%s' "$ps_script" | iconv -f UTF-8 -t UTF-16LE | base64 | tr -d '\n')"
    ssh "$WINDOWS_SSH" powershell -NoProfile -EncodedCommand "$encoded"
}

MISSING_REQUIRED=no

write_status timestamp_utc "$STAMP"
write_status lane N-PINK
write_status serial "$N_PINK_SERIAL"
write_status expected_product "$EXPECTED_PRODUCT"
write_status repo_root "$REPO_ROOT"
write_status status_file "$STATUS_FILE"
write_status log_dir "$LOG_DIR"
write_status volatile_sha256_expected "$VOLATILE_SHA"
write_status metadata_sha256_expected "$METADATA_SHA"
write_status windows_volatile_path "$WINDOWS_VOLATILE_PATH"
write_status check_windows "$CHECK_WINDOWS"

require_path lane_file "$LANE_FILE"
require_path board_file "$BOARD_FILE"
require_path volatile_capsule "$VOLATILE_CAPSULE"
require_path destructive_capsule "$DESTRUCTIVE_CAPSULE"
require_path auditor "$AUDITOR_SCRIPT"
require_path rootfs_reviewer "$ROOTFS_REVIEWER"
require_path metadata_collector "$METADATA_COLLECTOR"
require_path rootfs_decision "$ROOTFS_DECISION"
require_path decisions "$DECISIONS_FILE"

ROOTFS_SIGNED_OFF=no
if grep -F -q '[x] Charlie has reviewed this doc and recorded approval here.' "$REPO_ROOT/$ROOTFS_DECISION" 2>/dev/null; then
    ROOTFS_SIGNED_OFF=yes
fi
write_status rootfs_target_signed_off "$ROOTFS_SIGNED_OFF"

FIRST_DESTRUCTIVE_UNLOCK=no
if awk -F'|' '
    NR > 2 {
        decision = tolower($3)
        if (decision !~ /^[[:space:]]*no[[:space:]]/ &&
            decision ~ /destructive-write/ &&
            decision ~ /(unlock|recovery|recovered)/ &&
            decision ~ /(approved|clean|recorded|unlocked)/) {
            found = 1
        }
    }
    END { exit found ? 0 : 1 }
' "$REPO_ROOT/$DECISIONS_FILE" 2>/dev/null; then
    FIRST_DESTRUCTIVE_UNLOCK=yes
fi
write_status first_destructive_recovery_recorded "$FIRST_DESTRUCTIVE_UNLOCK"

LOCAL_POLLER_COUNT="$(local_poller_count)"
write_status local_poller_count "$LOCAL_POLLER_COUNT"

run_capture d6_audit_no_manifest "$REPO_ROOT/$AUDITOR_SCRIPT"
D6_AUDIT_RESULT="$(field_from_file audit_result "$LOG_DIR/d6_audit_no_manifest.log")"
D6_AUDIT_GAP_COUNT="$(field_from_file gap_count "$LOG_DIR/d6_audit_no_manifest.log")"
write_status d6_audit_result "${D6_AUDIT_RESULT:-missing}"
write_status d6_audit_gap_count "${D6_AUDIT_GAP_COUNT:-missing}"

WINDOWS_VOLATILE_EXISTS=unchecked
WINDOWS_VOLATILE_SHA=unchecked
WINDOWS_POLLER_COUNT=unchecked
WINDOWS_PROBE_RC=unchecked
WINDOWS_VOLATILE_DRILL_COUNT=unchecked
WINDOWS_VOLATILE_ZIP_COUNT=unchecked
if [ "$CHECK_WINDOWS" = yes ]; then
    run_capture windows_probe_check windows_probe_check
    WINDOWS_PROBE_RC="$(field_from_file windows_probe_check_exit_code "$STATUS_FILE")"
    WINDOWS_LOG="$LOG_DIR/windows_probe_check.log"
    WINDOWS_VOLATILE_EXISTS="$(field_from_file windows_volatile_exists "$WINDOWS_LOG")"
    WINDOWS_VOLATILE_SHA="$(field_from_file windows_volatile_sha256 "$WINDOWS_LOG")"
    WINDOWS_POLLER_COUNT="$(field_from_file windows_poller_count "$WINDOWS_LOG")"
    WINDOWS_VOLATILE_DRILL_COUNT="$(field_from_file windows_volatile_drill_count "$WINDOWS_LOG")"
    WINDOWS_VOLATILE_ZIP_COUNT="$(field_from_file windows_volatile_zip_count "$WINDOWS_LOG")"
    write_status windows_volatile_exists "${WINDOWS_VOLATILE_EXISTS:-missing}"
    write_status windows_volatile_sha256 "${WINDOWS_VOLATILE_SHA:-missing}"
    write_status windows_poller_count "${WINDOWS_POLLER_COUNT:-missing}"
    write_status windows_volatile_drill_count "${WINDOWS_VOLATILE_DRILL_COUNT:-missing}"
    write_status windows_volatile_latest_drill "$(field_from_file windows_volatile_latest_drill "$WINDOWS_LOG")"
    write_status windows_volatile_latest_drill_utc "$(field_from_file windows_volatile_latest_drill_utc "$WINDOWS_LOG")"
    write_status windows_volatile_zip_count "${WINDOWS_VOLATILE_ZIP_COUNT:-missing}"
    write_status windows_volatile_latest_zip "$(field_from_file windows_volatile_latest_zip "$WINDOWS_LOG")"
    write_status windows_volatile_latest_zip_utc "$(field_from_file windows_volatile_latest_zip_utc "$WINDOWS_LOG")"
    write_status windows_volatile_latest_zip_sha256 "$(field_from_file windows_volatile_latest_zip_sha256 "$WINDOWS_LOG")"
else
    write_status windows_volatile_exists unchecked
    write_status windows_volatile_sha256 unchecked
    write_status windows_poller_count unchecked
    write_status windows_volatile_drill_count unchecked
    write_status windows_volatile_latest_drill unchecked
    write_status windows_volatile_latest_drill_utc unchecked
    write_status windows_volatile_zip_count unchecked
    write_status windows_volatile_latest_zip unchecked
    write_status windows_volatile_latest_zip_utc unchecked
    write_status windows_volatile_latest_zip_sha256 unchecked
fi

LANE_STATUS="$READY_LANE_STATUS"
if [ "$MISSING_REQUIRED" = yes ]; then
    LANE_STATUS=BLOCKED_MISSING_LOCAL_ARTIFACT
elif [ "$LOCAL_POLLER_COUNT" != "0" ]; then
    LANE_STATUS=BLOCKED_STALE_LOCAL_POLLER
elif [ "$CHECK_WINDOWS" = yes ] && [ "${WINDOWS_PROBE_RC:-missing}" != "0" ]; then
    LANE_STATUS=BLOCKED_WINDOWS_STATUS_CHECK_FAILED
elif [ "$CHECK_WINDOWS" = yes ] && [ -z "${WINDOWS_POLLER_COUNT:-}" ]; then
    LANE_STATUS=BLOCKED_WINDOWS_STATUS_UNPARSED
elif [ "$CHECK_WINDOWS" = yes ] && [ "$WINDOWS_POLLER_COUNT" != "0" ]; then
    LANE_STATUS=BLOCKED_STALE_WINDOWS_POLLER
elif [ "$CHECK_WINDOWS" = yes ] && [ "${WINDOWS_VOLATILE_EXISTS:-missing}" != yes ]; then
    LANE_STATUS=BLOCKED_WINDOWS_VOLATILE_IMAGE_MISSING
elif [ "$CHECK_WINDOWS" = yes ] && [ "${WINDOWS_VOLATILE_SHA:-missing}" != "$VOLATILE_SHA" ]; then
    LANE_STATUS=BLOCKED_WINDOWS_VOLATILE_IMAGE_HASH
fi

write_status next_attended_capsule "$VOLATILE_CAPSULE"
write_status next_attended_label "$VOLATILE_LABEL"
write_status next_attended_commands "$NEXT_ATTENDED_COMMANDS"
write_status later_destructive_capsule "$DESTRUCTIVE_CAPSULE"
write_status lane_status "$LANE_STATUS"

ln -sfn "$(basename "$STATUS_FILE")" "$STATUS_DIR/latest.txt"

cat "$STATUS_FILE"
