#!/bin/bash
# Expose OS - review a host-side Pixel D6 metadata-rootfs staging bundle.
# @ref docs/pixel-rootfs-target-decision.md#host-side-bundle-prep-2026-05-03 - Bundle review is non-destructive and precedes any signed-off Pixel metadata write.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/review-pixel-d6-metadata-rootfs-bundle.sh /path/to/bundle

Optional environment:
  EXPECTED_LANE          Defaults to P-GREEN.
  EXPECTED_SERIAL        Defaults to 63180DLCQ000AN.
  EXPECTED_PRODUCT       Defaults to mustang.
  EXPECTED_TARGET_DIR    Defaults to /expose-metadata/d6.
  MAX_PAYLOAD_BYTES      Defaults to 16777216.
  EXPECTED_SOURCE_REF     Optional source_ref expected in manifest/marker.
  EXPECTED_ROOTFS_DOC_PATH Optional docs/rootfs_doc_path expected in manifest/marker.
EOF
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 1 ]; then
    usage
    exit 1
fi

BUNDLE_DIR="${1%/}"
EXPECTED_LANE="${EXPECTED_LANE:-P-GREEN}"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-63180DLCQ000AN}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-mustang}"
EXPECTED_TARGET_DIR="${EXPECTED_TARGET_DIR:-/expose-metadata/d6}"
MAX_PAYLOAD_BYTES="${MAX_PAYLOAD_BYTES:-16777216}"

MANIFEST_FILE="$BUNDLE_DIR/manifest.txt"
SHA256SUMS_FILE="$BUNDLE_DIR/SHA256SUMS"
PAYLOAD_DIR="$BUNDLE_DIR/payload"

PASS_COUNT=0
GAP_COUNT=0

status_line() {
    local status="$1"
    local gate="$2"
    local detail="$3"

    printf '%-5s %s - %s\n' "$status" "$gate" "$detail"
    if [ "$status" = "PASS" ]; then
        PASS_COUNT=$((PASS_COUNT + 1))
    else
        GAP_COUNT=$((GAP_COUNT + 1))
    fi
}

require_command() {
    local command_name="$1"

    if command -v "$command_name" >/dev/null 2>&1; then
        status_line PASS "command:$command_name" "$(command -v "$command_name")"
    else
        status_line GAP "command:$command_name" "missing"
    fi
}

require_file() {
    local path="$1"
    local gate="$2"

    if [ -f "$path" ]; then
        status_line PASS "$gate" "$path"
    else
        status_line GAP "$gate" "missing $path"
    fi
}

require_dir() {
    local path="$1"
    local gate="$2"

    if [ -d "$path" ]; then
        status_line PASS "$gate" "$path"
    else
        status_line GAP "$gate" "missing $path"
    fi
}

manifest_value() {
    local key="$1"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$MANIFEST_FILE"
}

file_value() {
    local path="$1"
    local key="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$path"
}

value_equals() {
    local gate="$1"
    local actual="$2"
    local expected="$3"

    if [ "$actual" = "$expected" ]; then
        status_line PASS "$gate" "$actual"
    else
        status_line GAP "$gate" "expected '$expected', got '${actual:-missing}'"
    fi
}

value_nonempty() {
    local gate="$1"
    local actual="$2"

    if [ -n "$actual" ]; then
        status_line PASS "$gate" "$actual"
    else
        status_line GAP "$gate" "missing"
    fi
}

is_uint() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
        *) return 0 ;;
    esac
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    else
        shasum -a 256 "$1" | awk '{ print $1 }'
    fi
}

payload_size() {
    find "$1" -type f -print0 |
        xargs -0 wc -c |
        awk '$2 == "total" { total = $1 } $2 != "total" { sum += $1 } END { print total ? total : sum + 0 }'
}

check_hash_entry() {
    local expected_hash="$1"
    local relative_path="$2"
    local candidate_path=""
    local actual_hash=""

    if [ -f "$BUNDLE_DIR/$relative_path" ]; then
        candidate_path="$BUNDLE_DIR/$relative_path"
    elif [ -f "$PAYLOAD_DIR/$relative_path" ]; then
        candidate_path="$PAYLOAD_DIR/$relative_path"
    else
        status_line GAP "sha256:$relative_path" "missing file for checksum entry"
        return
    fi

    actual_hash="$(sha256_file "$candidate_path")"
    if [ "$actual_hash" = "$expected_hash" ]; then
        status_line PASS "sha256:$relative_path" "$actual_hash"
    else
        status_line GAP "sha256:$relative_path" "expected $expected_hash, got $actual_hash"
    fi
}

echo "Pixel D6 Metadata Rootfs Bundle Review"
echo "bundle_dir=$BUNDLE_DIR"
echo "expected_lane=$EXPECTED_LANE"
echo "expected_serial=$EXPECTED_SERIAL"
echo "expected_product=$EXPECTED_PRODUCT"
echo "expected_target_dir=$EXPECTED_TARGET_DIR"
echo

if [ ! -d "$BUNDLE_DIR" ]; then
    echo "ERROR: Bundle directory not found: $BUNDLE_DIR" >&2
    exit 1
fi

require_command awk
require_command find
require_command grep
require_command tar
if command -v sha256sum >/dev/null 2>&1 || command -v shasum >/dev/null 2>&1; then
    status_line PASS command:sha256 "sha256sum/shasum available"
else
    status_line GAP command:sha256 "missing sha256sum and shasum"
fi

require_file "$MANIFEST_FILE" manifest
require_file "$SHA256SUMS_FILE" sha256sums
require_dir "$PAYLOAD_DIR" payload_dir

if [ ! -f "$MANIFEST_FILE" ]; then
    echo
    echo "result=FAIL"
    exit 1
fi

LABEL="$(manifest_value label)"
TARGET_LANE="$(manifest_value target_lane)"
TARGET_SERIAL="$(manifest_value target_serial)"
TARGET_PRODUCT="$(manifest_value target_product)"
TARGET_DIR="$(manifest_value target_dir)"
MANIFEST_PAYLOAD_BYTES="$(manifest_value payload_bytes)"
MANIFEST_BUDGET_BYTES="$(manifest_value metadata_budget_bytes)"
BUSYBOX_SHA256="$(manifest_value busybox_sha256)"
BUSYBOX_SIZE="$(manifest_value busybox_size)"
SOURCE_REF="$(manifest_value source_ref)"
ROOTFS_DOC_PATH="$(manifest_value rootfs_doc_path)"
TARBALL_PATH="$BUNDLE_DIR/$LABEL.tar"

value_nonempty label "$LABEL"
value_equals target_lane "$TARGET_LANE" "$EXPECTED_LANE"
value_equals target_serial "$TARGET_SERIAL" "$EXPECTED_SERIAL"
value_equals target_product "$TARGET_PRODUCT" "$EXPECTED_PRODUCT"
value_equals target_dir "$TARGET_DIR" "$EXPECTED_TARGET_DIR"
value_nonempty busybox_sha256 "$BUSYBOX_SHA256"
value_nonempty busybox_size "$BUSYBOX_SIZE"
if [ -n "${EXPECTED_SOURCE_REF:-}" ]; then
    value_equals source_ref "$SOURCE_REF" "$EXPECTED_SOURCE_REF"
elif [ -n "$SOURCE_REF" ]; then
    status_line PASS source_ref "$SOURCE_REF"
fi
if [ -n "${EXPECTED_ROOTFS_DOC_PATH:-}" ]; then
    value_equals rootfs_doc_path "$ROOTFS_DOC_PATH" "$EXPECTED_ROOTFS_DOC_PATH"
elif [ -n "$ROOTFS_DOC_PATH" ]; then
    status_line PASS rootfs_doc_path "$ROOTFS_DOC_PATH"
fi

if is_uint "$MANIFEST_PAYLOAD_BYTES"; then
    status_line PASS manifest_payload_bytes "$MANIFEST_PAYLOAD_BYTES"
else
    status_line GAP manifest_payload_bytes "not numeric: ${MANIFEST_PAYLOAD_BYTES:-missing}"
fi

if is_uint "$MANIFEST_BUDGET_BYTES"; then
    status_line PASS manifest_budget_bytes "$MANIFEST_BUDGET_BYTES"
else
    status_line GAP manifest_budget_bytes "not numeric: ${MANIFEST_BUDGET_BYTES:-missing}"
fi

if is_uint "$MAX_PAYLOAD_BYTES" && is_uint "$MANIFEST_PAYLOAD_BYTES"; then
    if [ "$MANIFEST_PAYLOAD_BYTES" -le "$MAX_PAYLOAD_BYTES" ]; then
        status_line PASS max_payload_guard "$MANIFEST_PAYLOAD_BYTES <= $MAX_PAYLOAD_BYTES"
    else
        status_line GAP max_payload_guard "$MANIFEST_PAYLOAD_BYTES > $MAX_PAYLOAD_BYTES"
    fi
else
    status_line GAP max_payload_guard "non-numeric max or payload"
fi

if [ -d "$PAYLOAD_DIR" ]; then
    RECALC_PAYLOAD_BYTES="$(payload_size "$PAYLOAD_DIR")"
    value_equals payload_bytes_recalc "$RECALC_PAYLOAD_BYTES" "$MANIFEST_PAYLOAD_BYTES"
else
    status_line GAP payload_bytes_recalc "missing payload directory"
fi

require_dir "$PAYLOAD_DIR/d6" payload_d6_dir
require_file "$PAYLOAD_DIR/d6/bin/busybox" payload_busybox
require_file "$PAYLOAD_DIR/d6/init" payload_init
require_file "$PAYLOAD_DIR/d6/marker.txt" payload_marker
require_file "$PAYLOAD_DIR/d6/evidence/README.txt" payload_evidence_readme
require_file "$TARBALL_PATH" payload_tarball

if [ -x "$PAYLOAD_DIR/d6/bin/busybox" ]; then
    status_line PASS payload_busybox_executable "$PAYLOAD_DIR/d6/bin/busybox"
else
    status_line GAP payload_busybox_executable "not executable"
fi

if [ -x "$PAYLOAD_DIR/d6/init" ]; then
    status_line PASS payload_init_executable "$PAYLOAD_DIR/d6/init"
else
    status_line GAP payload_init_executable "not executable"
fi

if [ -f "$PAYLOAD_DIR/d6/init" ] && grep -F -q '#!/expose-metadata/d6/bin/busybox sh' "$PAYLOAD_DIR/d6/init"; then
    status_line PASS payload_init_shebang "targets /expose-metadata/d6 busybox"
else
    status_line GAP payload_init_shebang "missing expected shebang"
fi

if [ -f "$PAYLOAD_DIR/d6/marker.txt" ]; then
    value_equals marker_target_serial "$(file_value "$PAYLOAD_DIR/d6/marker.txt" target_serial)" "$EXPECTED_SERIAL"
    value_equals marker_target_product "$(file_value "$PAYLOAD_DIR/d6/marker.txt" target_product)" "$EXPECTED_PRODUCT"
    value_equals marker_target "$(file_value "$PAYLOAD_DIR/d6/marker.txt" target)" "$EXPECTED_TARGET_DIR"
    if [ -n "${EXPECTED_SOURCE_REF:-}" ]; then
        value_equals marker_source_ref "$(file_value "$PAYLOAD_DIR/d6/marker.txt" source_ref)" "$EXPECTED_SOURCE_REF"
    fi
    if [ -n "${EXPECTED_ROOTFS_DOC_PATH:-}" ]; then
        value_equals marker_docs "$(file_value "$PAYLOAD_DIR/d6/marker.txt" docs)" "$EXPECTED_ROOTFS_DOC_PATH"
    fi
fi

if [ -d "$PAYLOAD_DIR" ]; then
    UNEXPECTED_TOP="$(find "$PAYLOAD_DIR" -mindepth 1 -maxdepth 1 ! -name d6 -print | head -1)"
    if [ -z "$UNEXPECTED_TOP" ]; then
        status_line PASS payload_top_level "only d6"
    else
        status_line GAP payload_top_level "unexpected top-level entry $UNEXPECTED_TOP"
    fi
fi

if [ -f "$SHA256SUMS_FILE" ]; then
    while read -r expected_hash relative_path extra; do
        if [ -z "${expected_hash:-}" ]; then
            continue
        fi
        if [ -n "${extra:-}" ]; then
            status_line GAP "sha256:$relative_path" "unexpected extra fields in SHA256SUMS"
            continue
        fi
        if [ "${#expected_hash}" -ne 64 ] || ! printf '%s' "$expected_hash" | LC_ALL=C grep -E -q '^[0-9A-Fa-f]{64}$'; then
            status_line GAP "sha256:$relative_path" "invalid hash '$expected_hash'"
            continue
        fi
        check_hash_entry "$expected_hash" "$relative_path"
    done <"$SHA256SUMS_FILE"
fi

if [ -f "$TARBALL_PATH" ]; then
    INVALID_TAR_ENTRY="$(tar -tf "$TARBALL_PATH" | awk '$0 !~ /^d6(\/|$)/ || $0 ~ /(^|\/)\.\.(\/|$)/ || $0 ~ /^\// { print; exit }')"
    if [ -z "$INVALID_TAR_ENTRY" ]; then
        status_line PASS tar_paths "all entries stay under d6/"
    else
        status_line GAP tar_paths "invalid entry $INVALID_TAR_ENTRY"
    fi
fi

echo
echo "pass_count=$PASS_COUNT"
echo "gap_count=$GAP_COUNT"

if [ "$GAP_COUNT" -eq 0 ]; then
    echo "result=PASS"
    exit 0
fi

echo "result=FAIL"
exit 1
