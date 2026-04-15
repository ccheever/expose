#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro service-package review
# @ref LLP 0106#ntpi-container-format-from-static-analysis-of-nothingflashtoolexe-2026-04-13 — the local service package is a real candidate, but static host inspection does not by itself prove an exact stock-build match
# @ref LLP 0109#staged-windows-path-under-test — the read-only validated Windows path still needs a reproducible local review of what the staged package does and does not prove

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/review-nothing-phone-service-package.sh [service-package-dir]

Default service-package directory:
  roms-etc/nothing-4a-pro-unbrick-20260204/.../Nothing Phone(4a) Pro_25111Pro_release_user_ntpi_20260204_221542

The review is local and read-only. It inventories the extracted Windows tool bundle,
checks the NTPI plaintext header, searches the EXE for rawprogram / patch / melf
references, and checks whether simple plaintext searches prove an exact build match.

Optional environment:
  EXPECTED_BUILD_INCREMENTAL=2601281407
  ADJACENT_BUILD_INCREMENTAL=2603231635
  EXPECTED_DEVICE_MARKERS='FroggerPro A069P 25111Pro'
  HASH_NTPI_SHA256=yes   # default: no
EOF
}

trim_cr() {
    tr -d '\r'
}

join_lines() {
    local file="$1"
    if [ ! -s "$file" ]; then
        printf '\n'
        return
    fi

    paste -sd'|' "$file"
    printf '\n'
}

append_gap() {
    local gap="$1"
    GAPS+=("$gap")
    printf '%s\n' "$gap" >>"$GAPS_FILE"
}

sha256_or_skipped() {
    local path="$1"
    local allow="${2:-yes}"

    if [ "$allow" != "yes" ]; then
        printf 'skipped\n'
        return
    fi

    shasum -a 256 "$path" | awk '{ print $1 }'
}

bool_from_file_hit() {
    local path="$1"
    if [ -s "$path" ]; then
        printf 'yes\n'
    else
        printf 'no\n'
    fi
}

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"

DEFAULT_SERVICE_PACKAGE_DIR="$REPO_ROOT/roms-etc/nothing-4a-pro-unbrick-20260204/Nothing Phone (4a) Pro (A069P) (FroggerPro) 25111Pro [Nothing OS4.1 Android 16] Unbrick Firmware & FRP Reset File [20260204_221542]_Filewale-2.com/Nothing Phone(4a) Pro_25111Pro_release_user_ntpi_20260204_221542"

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    usage
    exit 0
fi

SERVICE_PACKAGE_DIR="${1:-$DEFAULT_SERVICE_PACKAGE_DIR}"
EXPECTED_BUILD_INCREMENTAL="${EXPECTED_BUILD_INCREMENTAL:-2601281407}"
ADJACENT_BUILD_INCREMENTAL="${ADJACENT_BUILD_INCREMENTAL:-2603231635}"
EXPECTED_DEVICE_MARKERS="${EXPECTED_DEVICE_MARKERS:-FroggerPro A069P 25111Pro}"
HASH_NTPI_SHA256="${HASH_NTPI_SHA256:-no}"

OUTPUT_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/firmware/nothing-4a-pro/service-package-review"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
GAPS_FILE="$OUTPUT_DIR/gaps.txt"
FILE_INVENTORY_FILE="$OUTPUT_DIR/file-inventory.txt"
NTPI_HEADER_HEX_FILE="$OUTPUT_DIR/ntpi-header-hex.txt"
EXE_MARKERS_FILE="$OUTPUT_DIR/exe-markers.txt"
NTPI_MARKERS_FILE="$OUTPUT_DIR/ntpi-markers.txt"

mkdir -p "$OUTPUT_DIR"
: >"$GAPS_FILE"
: >"$FILE_INVENTORY_FILE"
: >"$EXE_MARKERS_FILE"
: >"$NTPI_MARKERS_FILE"

GAPS=()

if [ ! -d "$SERVICE_PACKAGE_DIR" ]; then
    echo "ERROR: service-package directory not found: $SERVICE_PACKAGE_DIR" >&2
    exit 1
fi

NTPI_PATH="$(find "$SERVICE_PACKAGE_DIR" -maxdepth 1 -type f -name '*.ntpi' | head -1)"
EXE_PATH="$(find "$SERVICE_PACKAGE_DIR" -maxdepth 1 -type f -name 'NothingFlashTool.exe' | head -1)"
FLASH_DLL_PATH="$(find "$SERVICE_PACKAGE_DIR" -maxdepth 1 -type f -name 'flash.dll' | head -1)"
IMAGECHECKER_DLL_PATH="$(find "$SERVICE_PACKAGE_DIR" -maxdepth 1 -type f -name 'imageChecker.dll' | head -1)"
GUIDE_PDF_PATH="$(find "$SERVICE_PACKAGE_DIR" -maxdepth 1 -type f -name '*.pdf' | head -1)"

for path in "$NTPI_PATH" "$EXE_PATH" "$FLASH_DLL_PATH" "$IMAGECHECKER_DLL_PATH" "$GUIDE_PDF_PATH"; do
    if [ -z "$path" ] || [ ! -f "$path" ]; then
        append_gap "expected service-package component missing from $SERVICE_PACKAGE_DIR"
        break
    fi
done

find "$SERVICE_PACKAGE_DIR" -maxdepth 1 -type f -print0 |
    while IFS= read -r -d '' file_path; do
        printf '%s\tbytes=%s\tsha256=%s\n' \
            "$(basename "$file_path")" \
            "$(wc -c <"$file_path" | tr -d ' ')" \
            "$(sha256_or_skipped "$file_path" "$([ "$(basename "$file_path")" = "$(basename "$NTPI_PATH")" ] && printf '%s' "$HASH_NTPI_SHA256" || printf yes)")" \
            >>"$FILE_INVENTORY_FILE"
    done

if [ -n "$NTPI_PATH" ] && [ -f "$NTPI_PATH" ]; then
    xxd -g 1 -l 64 "$NTPI_PATH" >"$NTPI_HEADER_HEX_FILE"
    NTPI_HEADER_MAGIC="$(python3 - <<'PY' "$NTPI_PATH"
from pathlib import Path
import sys
path = Path(sys.argv[1])
with path.open('rb') as fh:
    data = fh.read(4)
print(data.decode('ascii', errors='replace'))
PY
)"
else
    NTPI_HEADER_MAGIC="missing"
fi

if [ "$NTPI_HEADER_MAGIC" != "NTPI" ]; then
    append_gap "NTPI header magic was '$NTPI_HEADER_MAGIC'; expected NTPI"
fi

if [ -n "$EXE_PATH" ] && [ -f "$EXE_PATH" ]; then
    strings -a -n 8 "$EXE_PATH" |
        rg -n -m 200 'LoadBinaryByNtpi|SparseReaderNtpi|ReadBackFiles|ReadBack Logs|ReadBack|25111Pro_DP_Full\.melf|25111Pro_DP_Lite\.melf|rawprogram[0-9_[:alnum:]\.-]*xml|patch[0-9_[:alnum:]\.-]*xml|Nothing Phone \(25111Pro\)|25111Pro' \
        >"$EXE_MARKERS_FILE" || true
fi

if [ -n "$NTPI_PATH" ] && [ -f "$NTPI_PATH" ]; then
    rg -a -n -m 120 "$EXPECTED_BUILD_INCREMENTAL|$ADJACENT_BUILD_INCREMENTAL|FroggerPro|A069P|25111Pro|rawprogram|patch|init_boot|vendor_boot|dtbo|vbmeta" \
        "$NTPI_PATH" >"$NTPI_MARKERS_FILE" || true
fi

EXE_LOADBINARY_MARKER="$(grep -F -q 'LoadBinaryByNtpi' "$EXE_MARKERS_FILE" && printf yes || printf no)"
EXE_RAWPROGRAM_MARKER="$(grep -F -q 'rawprogram0.xml' "$EXE_MARKERS_FILE" && printf yes || printf no)"
EXE_PATCH_MARKER="$(grep -F -q 'patch_all.xml' "$EXE_MARKERS_FILE" && printf yes || printf no)"
EXE_MELF_MARKER="$(grep -F -q '25111Pro_DP_Full.melf' "$EXE_MARKERS_FILE" && printf yes || printf no)"
EXE_READBACK_MARKER="$(grep -F -q 'ReadBack' "$EXE_MARKERS_FILE" && printf yes || printf no)"
NTPI_ANY_PLAINTEXT_MARKER="$(bool_from_file_hit "$NTPI_MARKERS_FILE")"
NTPI_EXPECTED_BUILD_MARKER="$(grep -F -q "$EXPECTED_BUILD_INCREMENTAL" "$NTPI_MARKERS_FILE" && printf yes || printf no)"
NTPI_ADJACENT_BUILD_MARKER="$(grep -F -q "$ADJACENT_BUILD_INCREMENTAL" "$NTPI_MARKERS_FILE" && printf yes || printf no)"
NTPI_DEVICE_MARKER="$(grep -E -q 'FroggerPro|A069P|25111Pro' "$NTPI_MARKERS_FILE" && printf yes || printf no)"

if [ "$NTPI_EXPECTED_BUILD_MARKER" != "yes" ]; then
    append_gap "NTPI payload does not expose the expected build incremental $EXPECTED_BUILD_INCREMENTAL through simple plaintext search"
fi

STATUS="service-package-static-build-marker-present"
if [ "$EXE_LOADBINARY_MARKER" != "yes" ] || [ "$EXE_RAWPROGRAM_MARKER" != "yes" ] || [ "$EXE_PATCH_MARKER" != "yes" ] || [ "$EXE_MELF_MARKER" != "yes" ]; then
    STATUS="service-package-incomplete-local-view"
fi
if [ "$NTPI_EXPECTED_BUILD_MARKER" != "yes" ]; then
    STATUS="service-package-candidate-opaque"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "status=$STATUS"
    echo "output_dir=$OUTPUT_DIR"
    echo "service_package_dir=$SERVICE_PACKAGE_DIR"
    echo "ntpi_path=$NTPI_PATH"
    echo "exe_path=$EXE_PATH"
    echo "flash_dll_path=$FLASH_DLL_PATH"
    echo "imagechecker_dll_path=$IMAGECHECKER_DLL_PATH"
    echo "guide_pdf_path=$GUIDE_PDF_PATH"
    echo "ntpi_header_magic=$NTPI_HEADER_MAGIC"
    echo "expected_build_incremental=$EXPECTED_BUILD_INCREMENTAL"
    echo "adjacent_build_incremental=$ADJACENT_BUILD_INCREMENTAL"
    echo "hash_ntpi_sha256=$HASH_NTPI_SHA256"
    echo "file_inventory=$FILE_INVENTORY_FILE"
    echo "ntpi_header_hex=$NTPI_HEADER_HEX_FILE"
    echo "exe_markers_file=$EXE_MARKERS_FILE"
    echo "ntpi_markers_file=$NTPI_MARKERS_FILE"
    echo "exe_loadbinarybyntpi_marker=$EXE_LOADBINARY_MARKER"
    echo "exe_rawprogram_marker=$EXE_RAWPROGRAM_MARKER"
    echo "exe_patch_marker=$EXE_PATCH_MARKER"
    echo "exe_melf_marker=$EXE_MELF_MARKER"
    echo "exe_readback_marker=$EXE_READBACK_MARKER"
    echo "ntpi_any_plaintext_marker=$NTPI_ANY_PLAINTEXT_MARKER"
    echo "ntpi_expected_build_marker=$NTPI_EXPECTED_BUILD_MARKER"
    echo "ntpi_adjacent_build_marker=$NTPI_ADJACENT_BUILD_MARKER"
    echo "ntpi_device_marker=$NTPI_DEVICE_MARKER"
    echo "gaps_file=$GAPS_FILE"
    echo "gap_count=${#GAPS[@]}"
    echo "gaps=$(join_lines "$GAPS_FILE")"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

if [ -s "$GAPS_FILE" ]; then
    echo
    echo "Service-package gaps:"
    sed -n '1,200p' "$GAPS_FILE"
fi
