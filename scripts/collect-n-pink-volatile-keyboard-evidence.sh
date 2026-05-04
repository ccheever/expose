#!/bin/bash
# Expose OS - collect/review N-PINK volatile keyboard Windows evidence.
# @ref LLP 0134#n-pink - Pink phone commands are attended; this script only handles retained evidence.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/collect-n-pink-volatile-keyboard-evidence.sh [options]

Finds the latest Windows drill directory for
n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010. If a matching evidence zip does not
exist, it runs the existing Windows export script against that drill directory.
It can optionally copy the zip back and review it locally. This script does not
run adb, fastboot, flash, reboot, or probe the phone.

Options:
  --output-dir DIR       Local directory for copied zips and summaries.
                         Default: $EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-evidence
  --windows-ssh TARGET   SSH target for the Windows bench.
                         Default: cchee@100.85.26.90.
  --label LABEL          Windows drill/export label to collect.
                         Default: n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010.
  --no-export            Do not run the Windows export script if only a drill
                         directory exists.
  --copy-back            Copy the Windows zip back to --output-dir using scp.
  --review               Review the copied zip locally. Implies --copy-back.
  -h, --help             Show this help.

Exit status:
  0  Evidence zip was found/exported; review passed if --review was used.
  3  No matching volatile keyboard drill directory exists yet.
  4  Review ran and reported needs-attention.
  1  Evidence collection failed.
  2  Bad command-line usage.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-evidence/$STAMP"
WINDOWS_SSH="${WINDOWS_SSH:-cchee@100.85.26.90}"
EXPORT_IF_NEEDED=yes
COPY_BACK=no
REVIEW=no

LABEL="${N_PINK_VOLATILE_LABEL:-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010}"
WINDOWS_REPO='C:\Users\cchee\projects\expose'

while [ "$#" -gt 0 ]; do
    case "$1" in
        --output-dir)
            [ "$#" -ge 2 ] || { echo "ERROR: --output-dir requires a value." >&2; exit 2; }
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --windows-ssh)
            [ "$#" -ge 2 ] || { echo "ERROR: --windows-ssh requires a value." >&2; exit 2; }
            WINDOWS_SSH="$2"
            shift 2
            ;;
        --label)
            [ "$#" -ge 2 ] || { echo "ERROR: --label requires a value." >&2; exit 2; }
            LABEL="$2"
            shift 2
            ;;
        --no-export)
            EXPORT_IF_NEEDED=no
            shift
            ;;
        --copy-back)
            COPY_BACK=yes
            shift
            ;;
        --review)
            REVIEW=yes
            COPY_BACK=yes
            shift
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

mkdir -p "$OUTPUT_DIR"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
WINDOWS_STATUS_FILE="$OUTPUT_DIR/windows-status.txt"
WINDOWS_EXPORT_FILE="$OUTPUT_DIR/windows-export.txt"
WINDOWS_ERROR_FILE="$OUTPUT_DIR/windows-error.txt"

run_windows_script() {
    local script="$1"
    local encoded

    encoded="$(printf '%s' "$script" | iconv -f UTF-8 -t UTF-16LE | base64 | tr -d '\n')"
    ssh "$WINDOWS_SSH" powershell -NoProfile -EncodedCommand "$encoded"
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

windows_to_scp_path() {
    local path="$1"
    local drive
    local rest

    path="${path//$'\r'/}"
    path="${path//\\//}"
    drive="${path%%:*}"
    rest="${path#*:}"
    printf '/%s:%s\n' "$drive" "$rest"
}

{
    echo "timestamp_utc=$STAMP"
    echo "label=$LABEL"
    echo "windows_ssh=$WINDOWS_SSH"
    echo "output_dir=$OUTPUT_DIR"
    echo "repo_root=$REPO_ROOT"
    echo "export_if_needed=$EXPORT_IF_NEEDED"
    echo "copy_back=$COPY_BACK"
    echo "review=$REVIEW"
} >"$SUMMARY_FILE"

status_script="$(cat <<PS
\$ErrorActionPreference = "Stop"
\$ProgressPreference = "SilentlyContinue"
\$label = "$LABEL"
\$repo = "$WINDOWS_REPO"
\$drillRoot = Join-Path \$repo "roms-etc\\nothing-persistent-boot-drills"
\$zipRoot = Join-Path \$repo "roms-etc\\nothing-windows-evidence-zips"
\$drills = @()
if (Test-Path -LiteralPath \$drillRoot) {
    \$drills = @(Get-ChildItem -LiteralPath \$drillRoot -Directory |
        Where-Object { \$_.Name -like "*\$label*" } |
        Sort-Object LastWriteTimeUtc -Descending)
}
"\$([string]'windows_volatile_drill_count=')\$((\$drills).Count)"
if (\$drills.Count -gt 0) {
    "\$([string]'windows_volatile_latest_drill=')\$(\$drills[0].FullName)"
    "\$([string]'windows_volatile_latest_drill_utc=')\$(\$drills[0].LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
}
\$zips = @()
if (Test-Path -LiteralPath \$zipRoot) {
    \$zips = @(Get-ChildItem -LiteralPath \$zipRoot -File |
        Where-Object { \$_.Name -like "*\$label*.zip" } |
        Sort-Object LastWriteTimeUtc -Descending)
}
"\$([string]'windows_volatile_zip_count=')\$((\$zips).Count)"
if (\$zips.Count -gt 0) {
    \$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath \$zips[0].FullName).Hash.ToLowerInvariant()
    "\$([string]'windows_volatile_latest_zip=')\$(\$zips[0].FullName)"
    "\$([string]'windows_volatile_latest_zip_utc=')\$(\$zips[0].LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
    "\$([string]'windows_volatile_latest_zip_sha256=')\$hash"
}
PS
)"

if ! run_windows_script "$status_script" >"$WINDOWS_STATUS_FILE" 2>"$WINDOWS_ERROR_FILE"; then
    cat "$WINDOWS_ERROR_FILE" >&2
    echo "collector_result=ERROR_WINDOWS_STATUS" >>"$SUMMARY_FILE"
    exit 1
fi

drill_count="$(summary_value windows_volatile_drill_count "$WINDOWS_STATUS_FILE")"
latest_drill="$(summary_value windows_volatile_latest_drill "$WINDOWS_STATUS_FILE")"
latest_drill_utc="$(summary_value windows_volatile_latest_drill_utc "$WINDOWS_STATUS_FILE")"
zip_count="$(summary_value windows_volatile_zip_count "$WINDOWS_STATUS_FILE")"
latest_zip="$(summary_value windows_volatile_latest_zip "$WINDOWS_STATUS_FILE")"
latest_zip_utc="$(summary_value windows_volatile_latest_zip_utc "$WINDOWS_STATUS_FILE")"
latest_zip_sha256="$(summary_value windows_volatile_latest_zip_sha256 "$WINDOWS_STATUS_FILE")"

{
    echo "windows_status_file=$WINDOWS_STATUS_FILE"
    echo "windows_volatile_drill_count=${drill_count:-missing}"
    echo "windows_volatile_latest_drill=$latest_drill"
    echo "windows_volatile_latest_drill_utc=$latest_drill_utc"
    echo "windows_volatile_zip_count=${zip_count:-missing}"
    echo "windows_volatile_latest_zip=$latest_zip"
    echo "windows_volatile_latest_zip_utc=$latest_zip_utc"
    echo "windows_volatile_latest_zip_sha256=$latest_zip_sha256"
} >>"$SUMMARY_FILE"

if [ "${drill_count:-0}" = 0 ]; then
    echo "collector_result=NO_VOLATILE_DRILL_YET" >>"$SUMMARY_FILE"
    cat "$SUMMARY_FILE"
    exit 3
fi

EXPORT_REASON=""
if [ "${zip_count:-0}" = 0 ]; then
    EXPORT_REASON=missing_zip
elif [ -n "$latest_drill_utc" ] && [ -n "$latest_zip_utc" ] &&
        [ "$latest_zip_utc" \< "$latest_drill_utc" ]; then
    EXPORT_REASON=zip_older_than_latest_drill
fi

if [ -n "$EXPORT_REASON" ]; then
    if [ "$EXPORT_IF_NEEDED" != yes ]; then
        echo "collector_result=DRILL_PRESENT_EXPORT_DISABLED" >>"$SUMMARY_FILE"
        echo "export_reason=$EXPORT_REASON" >>"$SUMMARY_FILE"
        cat "$SUMMARY_FILE"
        exit 1
    fi

    export_script="$(cat <<PS
\$ErrorActionPreference = "Stop"
\$ProgressPreference = "SilentlyContinue"
\$repo = "$WINDOWS_REPO"
\$drill = "$latest_drill"
\$script = Join-Path \$repo "scripts\\export-nothing-phone-pink-windows-bench-evidence.ps1"
& powershell -NoProfile -ExecutionPolicy Bypass -File \$script -Label "$LABEL" -DrillDir \$drill
PS
)"

    if ! run_windows_script "$export_script" >"$WINDOWS_EXPORT_FILE" 2>"$WINDOWS_ERROR_FILE"; then
        cat "$WINDOWS_ERROR_FILE" >&2
        echo "collector_result=ERROR_WINDOWS_EXPORT" >>"$SUMMARY_FILE"
        exit 1
    fi

    latest_zip="$(summary_value zip_path "$WINDOWS_EXPORT_FILE")"
    latest_zip_sha256="$(summary_value zip_sha256 "$WINDOWS_EXPORT_FILE")"
    {
        echo "export_reason=$EXPORT_REASON"
        echo "windows_export_file=$WINDOWS_EXPORT_FILE"
        echo "windows_export_zip=$latest_zip"
        echo "windows_export_zip_sha256=$latest_zip_sha256"
    } >>"$SUMMARY_FILE"
fi

local_zip=""
if [ "$COPY_BACK" = yes ]; then
    if [ -z "$latest_zip" ]; then
        echo "ERROR: no Windows zip path available to copy." >&2
        echo "collector_result=ERROR_NO_ZIP_TO_COPY" >>"$SUMMARY_FILE"
        exit 1
    fi

    scp_path="$(windows_to_scp_path "$latest_zip")"
    local_zip="$OUTPUT_DIR/$(basename "${latest_zip//\\//}")"
    if ! scp "$WINDOWS_SSH:$scp_path" "$local_zip" >"$OUTPUT_DIR/scp.log" 2>&1; then
        cat "$OUTPUT_DIR/scp.log" >&2
        echo "collector_result=ERROR_COPY_BACK" >>"$SUMMARY_FILE"
        exit 1
    fi
    local_sha="$(shasum -a 256 "$local_zip" | awk '{ print $1 }')"
    {
        echo "local_zip=$local_zip"
        echo "local_zip_sha256=$local_sha"
    } >>"$SUMMARY_FILE"
    if [ -n "$latest_zip_sha256" ] && [ "$local_sha" != "$latest_zip_sha256" ]; then
        echo "ERROR: copied zip hash mismatch: expected $latest_zip_sha256 got $local_sha" >&2
        echo "collector_result=ERROR_COPY_HASH_MISMATCH" >>"$SUMMARY_FILE"
        exit 1
    fi
fi

if [ "$REVIEW" = yes ]; then
    review_log="$OUTPUT_DIR/review.log"
    set +e
    "$REPO_ROOT/scripts/review-nothing-phone-pink-windows-bench.sh" --zip "$local_zip" >"$review_log" 2>&1
    review_rc=$?
    set -e
    review_dir="$(awk '
        /^output_dir=/ { sub(/^output_dir=/, ""); print; found=1; exit }
        /^Wrote Pink Windows bench review to: / { sub(/^Wrote Pink Windows bench review to: /, ""); print; found=1; exit }
    ' "$review_log" 2>/dev/null || true)"
    review_status="$(awk -F= '$1 == "status" { print $2; exit }' "$review_log" 2>/dev/null || true)"
    {
        echo "review_log=$review_log"
        echo "review_rc=$review_rc"
        echo "review_dir=$review_dir"
        echo "review_status=$review_status"
    } >>"$SUMMARY_FILE"
    if [ "$review_rc" -ne 0 ] || [ "$review_status" != passed ]; then
        echo "collector_result=REVIEW_NEEDS_ATTENTION" >>"$SUMMARY_FILE"
        cat "$SUMMARY_FILE"
        exit 4
    fi
fi

echo "collector_result=READY" >>"$SUMMARY_FILE"
cat "$SUMMARY_FILE"
