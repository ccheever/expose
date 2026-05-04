#!/bin/bash
# Expose OS - collect read-only Nothing D6 metadata-rootfs evidence from stock Android.
# @ref LLP 0120#s1-storage-rootfs-and-persistence - D6 needs an on-device rootfs file write and later readback evidence.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/collect-nothing-d6-metadata-rootfs-evidence.sh [options]

Options:
  --serial SERIAL       Required Android serial. For N-PINK: 003163628001520.
  --label LABEL         Evidence label. Default: nothing-d6-metadata-rootfs.
  --output-dir DIR      Output directory. Default is under $EXPOSE_BUILD_ROOT.
  --adb PATH            adb binary. Default: adb.
  -h, --help            Show this help.

This script is read-only. It lists and copies regular files under /metadata/d6
from stock Android after a D6 metadata-rootfs run. It does not flash, reboot,
erase, chmod, mount, or write to the phone.
EOF
}

SERIAL=""
LABEL="nothing-d6-metadata-rootfs"
OUTPUT_DIR=""
ADB="${ADB:-adb}"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --serial)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --serial needs a value" >&2
                exit 2
            }
            SERIAL="$2"
            shift 2
            ;;
        --label)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --label needs a value" >&2
                exit 2
            }
            LABEL="$2"
            shift 2
            ;;
        --output-dir)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --output-dir needs a value" >&2
                exit 2
            }
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --adb)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --adb needs a value" >&2
                exit 2
            }
            ADB="$2"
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

if [ -z "$SERIAL" ]; then
    echo "ERROR: --serial is required" >&2
    exit 2
fi

if [ -z "$OUTPUT_DIR" ]; then
    STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
    OUTPUT_DIR="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/d6-metadata-rootfs-evidence/$STAMP-$LABEL"
fi

mkdir -p "$OUTPUT_DIR/files"

SUMMARY="$OUTPUT_DIR/summary.txt"
FAILURES="$OUTPUT_DIR/capture-failures.txt"
: >"$SUMMARY"
: >"$FAILURES"

log_summary() {
    printf '%s\n' "$1" | tee -a "$SUMMARY"
}

record_failure() {
    printf '%s\n' "$1" | tee -a "$FAILURES" >&2
}

adb_cmd() {
    "$ADB" -s "$SERIAL" "$@"
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    else
        shasum -a 256 "$1" | awk '{ print $1 }'
    fi
}

safe_relpath() {
    local rel="$1"

    case "$rel" in
        ""|/*|*..*|*\\*|*\'*|*\"*|*' '*|*[^A-Za-z0-9._/+-]*)
            return 1
            ;;
        *)
            return 0
            ;;
    esac
}

copy_metadata_file() {
    local rel="$1"
    local out="$OUTPUT_DIR/files/$rel"
    local out_dir

    if ! safe_relpath "$rel"; then
        record_failure "unsafe-relative-path:$rel"
        return 0
    fi

    out_dir="$(dirname "$out")"
    mkdir -p "$out_dir"
    if adb_cmd exec-out cat "/metadata/d6/$rel" >"$out" 2>"$out.stderr"; then
        rm -f "$out.stderr"
        printf '%s  files/%s\n' "$(sha256_file "$out")" "$rel" >>"$OUTPUT_DIR/SHA256SUMS"
        log_summary "copied=$rel"
    else
        record_failure "copy-failed:$rel"
    fi
}

log_summary "label=$LABEL"
log_summary "serial=$SERIAL"
log_summary "output_dir=$OUTPUT_DIR"
log_summary "adb=$ADB"
log_summary "metadata_path=/metadata/d6"

if ! command -v "$ADB" >/dev/null 2>&1 && [ ! -x "$ADB" ]; then
    echo "ERROR: adb not found: $ADB" >&2
    exit 1
fi

if ! adb_cmd get-state >"$OUTPUT_DIR/adb-state.txt" 2>&1; then
    echo "ERROR: adb target not available for $SERIAL" >&2
    exit 1
fi

adb_cmd devices -l >"$OUTPUT_DIR/adb-devices.txt" 2>&1 || true
adb_cmd shell getprop >"$OUTPUT_DIR/getprop.txt" 2>&1 || record_failure "getprop"
adb_cmd shell id >"$OUTPUT_DIR/adb-shell-id.txt" 2>&1 || record_failure "adb-shell-id"
adb_cmd shell ls -ld /metadata /metadata/d6 >"$OUTPUT_DIR/metadata-d6-ls.txt" 2>&1 || record_failure "metadata-d6-ls"

if ! adb_cmd shell 'cd /metadata/d6 2>/dev/null || exit 20; find . -maxdepth 3 -type f 2>/dev/null | sed "s#^\./##" | sort' \
    >"$OUTPUT_DIR/metadata-d6-files.txt" 2>"$OUTPUT_DIR/metadata-d6-files.stderr"; then
    record_failure "metadata-d6-file-list"
fi

: >"$OUTPUT_DIR/SHA256SUMS"
if [ -s "$OUTPUT_DIR/metadata-d6-files.txt" ]; then
    while IFS= read -r rel; do
        [ -n "$rel" ] || continue
        copy_metadata_file "$rel"
    done <"$OUTPUT_DIR/metadata-d6-files.txt"
else
    record_failure "metadata-d6-empty-or-unreadable"
fi

if [ -s "$FAILURES" ]; then
    log_summary "result=FAIL"
    exit 1
fi

rm -f "$FAILURES"
log_summary "result=PASS"
