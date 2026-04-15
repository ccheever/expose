#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro service-manifest surface review
# @ref LLP 0106#phase-3-capture-pre-write-snapshots-and-approve-the-flash-plan - any future write needs a reviewable OEM manifest surface, not just a plausible service package
# @ref LLP 0099#pink-restore-write-set-review - the evidence-based first-write set exists now; this script checks whether the staged OEM bundle exposes a readable plan for it

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: bash ./scripts/review-nothing-phone-service-manifest-surface.sh [--service-package-dir /path] [--first-write-summary /path] [--build-root /path]

Defaults:
  service package dir -> ./roms-etc/nothing-4a-pro-unbrick-20260204/.../Nothing Phone(4a) Pro_25111Pro_release_user_ntpi_20260204_221542
  first-write summary -> latest summary under ~/expose-build/firmware/nothing-4a-pro/pink-restore-write-set-review/
  build root -> ~/expose-build

This review is fully offline and read-only. It inventories the staged service
bundle, checks whether any readable rawprogram / patch manifests actually exist,
extracts the manifest-variant hints exposed by NothingFlashTool.exe, attempts a
cheap host-side archive probe of the NTPI container, and maps the result against
the current evidence-based first-write set from the pink restore review.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

require_dir() {
    if [ ! -d "$1" ]; then
        echo "ERROR: Required directory not found: $1" >&2
        exit 1
    fi
}

require_file() {
    if [ ! -f "$1" ]; then
        echo "ERROR: Required file not found: $1" >&2
        exit 1
    fi
}

latest_summary() {
    local root="$1"
    find "$root" -name summary.txt 2>/dev/null | sort | tail -1
}

parse_summary_value() {
    local key="$1"
    local file="$2"
    sed -n "s/^${key}=//p" "$file" | head -1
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

line_count() {
    local file="$1"
    if [ ! -f "$file" ]; then
        printf '0\n'
        return
    fi

    wc -l <"$file" | tr -d ' '
}

append_gap() {
    local gap="$1"
    GAPS+=("$gap")
    printf '%s\n' "$gap" >>"$GAPS_FILE"
}

find_single_file() {
    local dir="$1"
    local pattern="$2"
    find "$dir" -maxdepth 1 -type f -name "$pattern" | sort | head -1
}

require_command awk
require_command file
require_command find
require_command grep
require_command paste
require_command rg
require_command sed
require_command sort
require_command strings
require_command tr
require_command wc

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"

DEFAULT_SERVICE_PACKAGE_DIR="$REPO_ROOT/roms-etc/nothing-4a-pro-unbrick-20260204/Nothing Phone (4a) Pro (A069P) (FroggerPro) 25111Pro [Nothing OS4.1 Android 16] Unbrick Firmware & FRP Reset File [20260204_221542]_Filewale-2.com/Nothing Phone(4a) Pro_25111Pro_release_user_ntpi_20260204_221542"
FIRST_WRITE_REVIEW_ROOT_DEFAULT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/pink-restore-write-set-review"

SERVICE_PACKAGE_DIR="$DEFAULT_SERVICE_PACKAGE_DIR"
FIRST_WRITE_SUMMARY=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --service-package-dir)
            SERVICE_PACKAGE_DIR="$2"
            shift 2
            ;;
        --first-write-summary)
            FIRST_WRITE_SUMMARY="$2"
            shift 2
            ;;
        --build-root)
            EXPOSE_BUILD_ROOT="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown option: $1" >&2
            usage
            exit 1
            ;;
    esac
done

if [ -z "$FIRST_WRITE_SUMMARY" ]; then
    FIRST_WRITE_SUMMARY="$(latest_summary "$FIRST_WRITE_REVIEW_ROOT_DEFAULT")"
fi

require_dir "$SERVICE_PACKAGE_DIR"
require_file "$FIRST_WRITE_SUMMARY"

OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/service-manifest-surface-review"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
GAPS_FILE="$OUTPUT_DIR/gaps.txt"
SERVICE_FILE_INVENTORY_FILE="$OUTPUT_DIR/service-package-files.txt"
EXE_STRINGS_FILE="$OUTPUT_DIR/nothingflashtool.strings.txt"
EXE_MARKERS_FILE="$OUTPUT_DIR/nothingflashtool-manifest-markers.txt"
RAWPROGRAM_VARIANTS_FILE="$OUTPUT_DIR/rawprogram-variants.txt"
PATCH_VARIANTS_FILE="$OUTPUT_DIR/patch-variants.txt"
MELF_VARIANTS_FILE="$OUTPUT_DIR/melf-variants.txt"
SERVICE_PACKAGE_MANIFESTS_FILE="$OUTPUT_DIR/service-package-readable-manifests.txt"
REPO_MANIFESTS_FILE="$OUTPUT_DIR/repo-readable-manifests.txt"
FIRST_WRITE_PARTITIONS_FILE="$OUTPUT_DIR/first-write-partitions.txt"
FIRST_WRITE_PARTITION_HITS_FILE="$OUTPUT_DIR/first-write-partition-hits.txt"
NTPI_ARCHIVE_PROBE_FILE="$OUTPUT_DIR/ntpi-archive-probe.txt"
FILE_TYPES_FILE="$OUTPUT_DIR/file-types.txt"

mkdir -p "$OUTPUT_DIR"
: >"$GAPS_FILE"
: >"$SERVICE_FILE_INVENTORY_FILE"
: >"$EXE_MARKERS_FILE"
: >"$RAWPROGRAM_VARIANTS_FILE"
: >"$PATCH_VARIANTS_FILE"
: >"$MELF_VARIANTS_FILE"
: >"$SERVICE_PACKAGE_MANIFESTS_FILE"
: >"$REPO_MANIFESTS_FILE"
: >"$FIRST_WRITE_PARTITIONS_FILE"
: >"$FIRST_WRITE_PARTITION_HITS_FILE"
: >"$NTPI_ARCHIVE_PROBE_FILE"
: >"$FILE_TYPES_FILE"

GAPS=()

NTPI_PATH="$(find_single_file "$SERVICE_PACKAGE_DIR" '*.ntpi')"
EXE_PATH="$(find_single_file "$SERVICE_PACKAGE_DIR" 'NothingFlashTool.exe')"
FLASH_DLL_PATH="$(find_single_file "$SERVICE_PACKAGE_DIR" 'flash.dll')"
IMAGECHECKER_DLL_PATH="$(find_single_file "$SERVICE_PACKAGE_DIR" 'imageChecker.dll')"

require_file "$NTPI_PATH"
require_file "$EXE_PATH"

find "$SERVICE_PACKAGE_DIR" -maxdepth 1 -type f | sort >"$SERVICE_FILE_INVENTORY_FILE"
file "$NTPI_PATH" "$EXE_PATH" ${FLASH_DLL_PATH:+"$FLASH_DLL_PATH"} ${IMAGECHECKER_DLL_PATH:+"$IMAGECHECKER_DLL_PATH"} >"$FILE_TYPES_FILE"

LC_ALL=C strings -a -n 8 "$EXE_PATH" >"$EXE_STRINGS_FILE"
rg -n -m 400 'LoadBinaryByNtpi|SparseReaderNtpi|ReadBack|Check Status|Change Board|25111(Pro)?_DP_(Full|Lite)\.melf|rawprogram[0-9_[:alnum:]\.-]*xml|patch[0-9_[:alnum:]\.-]*xml|no_persist|find each partition rawprogram config|find each partition patch config|Parsing rawprogram to partition table failed|ReadBack Partition Successfully' \
    "$EXE_STRINGS_FILE" >"$EXE_MARKERS_FILE" || true

grep -Eo 'rawprogram[0-9_[:alnum:]\.-]*xml' "$EXE_MARKERS_FILE" | sort -u >"$RAWPROGRAM_VARIANTS_FILE" || true
grep -Eo 'patch[0-9_[:alnum:]\.-]*xml' "$EXE_MARKERS_FILE" | sort -u >"$PATCH_VARIANTS_FILE" || true
grep -Eo '[0-9A-Za-z_]+_DP_(Full|Lite)\.melf' "$EXE_MARKERS_FILE" | sort -u >"$MELF_VARIANTS_FILE" || true

find "$SERVICE_PACKAGE_DIR" -type f \( -name 'rawprogram*.xml' -o -name 'patch*.xml' \) | sort >"$SERVICE_PACKAGE_MANIFESTS_FILE" || true
find "$REPO_ROOT/roms-etc" -type f \( -name 'rawprogram*.xml' -o -name 'patch*.xml' \) | sort >"$REPO_MANIFESTS_FILE" || true

FIRST_WRITE_SET="$(parse_summary_value recommended_first_write_set "$FIRST_WRITE_SUMMARY")"
FIRST_WRITE_STATUS="$(parse_summary_value status "$FIRST_WRITE_SUMMARY")"
EXACT_BUILD_LOCAL_ASSETS_PRESENT="$(parse_summary_value exact_build_local_assets_present "$FIRST_WRITE_SUMMARY")"

if [ -z "$FIRST_WRITE_SET" ]; then
    echo "ERROR: first-write summary does not contain recommended_first_write_set: $FIRST_WRITE_SUMMARY" >&2
    exit 1
fi

printf '%s\n' "$FIRST_WRITE_SET" | tr '|' '\n' >"$FIRST_WRITE_PARTITIONS_FILE"

while IFS= read -r partition; do
    [ -n "$partition" ] || continue
    if grep -E -n "(^|[^[:alnum:]_])${partition}([^[:alnum:]_]|$)" "$EXE_STRINGS_FILE" >"$OUTPUT_DIR/.partition-hit.tmp" 2>/dev/null; then
        while IFS= read -r hit_line; do
            printf '%s\t%s\n' "$partition" "$hit_line" >>"$FIRST_WRITE_PARTITION_HITS_FILE"
        done <"$OUTPUT_DIR/.partition-hit.tmp"
    fi
done <"$FIRST_WRITE_PARTITIONS_FILE"
rm -f "$OUTPUT_DIR/.partition-hit.tmp"

NTPI_ARCHIVE_PROBE_METHOD="none"
NTPI_ARCHIVE_ENUMERABLE="no"
if command -v 7z >/dev/null 2>&1; then
    NTPI_ARCHIVE_PROBE_METHOD="7z"
    if 7z l "$NTPI_PATH" >"$NTPI_ARCHIVE_PROBE_FILE" 2>&1; then
        NTPI_ARCHIVE_ENUMERABLE="yes"
    fi
elif command -v 7zz >/dev/null 2>&1; then
    NTPI_ARCHIVE_PROBE_METHOD="7zz"
    if 7zz l "$NTPI_PATH" >"$NTPI_ARCHIVE_PROBE_FILE" 2>&1; then
        NTPI_ARCHIVE_ENUMERABLE="yes"
    fi
elif command -v bsdtar >/dev/null 2>&1; then
    NTPI_ARCHIVE_PROBE_METHOD="bsdtar"
    if bsdtar -tf "$NTPI_PATH" >"$NTPI_ARCHIVE_PROBE_FILE" 2>&1; then
        NTPI_ARCHIVE_ENUMERABLE="yes"
    fi
else
    printf 'no supported archive probe tool available (checked: 7z, 7zz, bsdtar)\n' >"$NTPI_ARCHIVE_PROBE_FILE"
fi

RAWPROGRAM_VARIANT_COUNT="$(line_count "$RAWPROGRAM_VARIANTS_FILE")"
PATCH_VARIANT_COUNT="$(line_count "$PATCH_VARIANTS_FILE")"
MELF_VARIANT_COUNT="$(line_count "$MELF_VARIANTS_FILE")"
SERVICE_PACKAGE_MANIFEST_COUNT="$(line_count "$SERVICE_PACKAGE_MANIFESTS_FILE")"
REPO_MANIFEST_COUNT="$(line_count "$REPO_MANIFESTS_FILE")"
FIRST_WRITE_PARTITION_HIT_COUNT="$(line_count "$FIRST_WRITE_PARTITION_HITS_FILE")"

EXE_LOADBINARY_MARKER="$(grep -F -q 'LoadBinaryByNtpi' "$EXE_MARKERS_FILE" && printf yes || printf no)"
EXE_READBACK_MARKER="$(grep -F -q 'ReadBack' "$EXE_MARKERS_FILE" && printf yes || printf no)"
EXE_PARTITION_PARSE_MARKERS="$(grep -F -q 'Parsing rawprogram to partition table failed' "$EXE_MARKERS_FILE" && printf yes || printf no)"
EXE_NO_PERSIST_VARIANT_PRESENT="$(grep -F -q '_no_persist' "$RAWPROGRAM_VARIANTS_FILE" && printf yes || printf no)"
FIRST_WRITE_PARTITION_SURFACE_PRESENT="no"
if [ "$FIRST_WRITE_PARTITION_HIT_COUNT" -gt 0 ]; then
    FIRST_WRITE_PARTITION_SURFACE_PRESENT="yes"
fi

READABLE_MANIFEST_SURFACE_PRESENT="no"
if [ "$SERVICE_PACKAGE_MANIFEST_COUNT" -gt 0 ] || [ "$REPO_MANIFEST_COUNT" -gt 0 ]; then
    READABLE_MANIFEST_SURFACE_PRESENT="yes"
fi

if [ "$SERVICE_PACKAGE_MANIFEST_COUNT" -eq 0 ]; then
    append_gap "no readable rawprogram*.xml or patch*.xml files exist inside the extracted 25111Pro service-package directory"
fi
if [ "$REPO_MANIFEST_COUNT" -eq 0 ]; then
    append_gap "no readable rawprogram*.xml or patch*.xml files are staged anywhere under roms-etc"
fi
if [ "$FIRST_WRITE_PARTITION_HIT_COUNT" -eq 0 ]; then
    append_gap "NothingFlashTool.exe strings do not expose slot-specific names for the current evidence-based first-write set"
fi
if [ "$NTPI_ARCHIVE_ENUMERABLE" != "yes" ]; then
    append_gap "cheap host-side archive probing did not enumerate the NTPI container"
fi
if [ "${EXACT_BUILD_LOCAL_ASSETS_PRESENT:-no}" != "yes" ]; then
    append_gap "the current first-write review still lacks exact-build local stock assets"
fi

OEM_WRITE_PLAN_REVIEWABLE="no"
STATUS="service-manifest-surface-opaque"
NEXT_STEP="dynamic-windows-capture-or-deeper-static-re"
if [ "$READABLE_MANIFEST_SURFACE_PRESENT" = "yes" ] && [ "$FIRST_WRITE_PARTITION_SURFACE_PRESENT" = "yes" ]; then
    OEM_WRITE_PLAN_REVIEWABLE="yes"
    STATUS="service-manifest-surface-readable"
    NEXT_STEP="review-readable-manifests-against-first-write-set"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "status=$STATUS"
    echo "output_dir=$OUTPUT_DIR"
    echo "service_package_dir=$SERVICE_PACKAGE_DIR"
    echo "first_write_summary=$FIRST_WRITE_SUMMARY"
    echo "first_write_status=$FIRST_WRITE_STATUS"
    echo "recommended_first_write_set=$FIRST_WRITE_SET"
    echo "exact_build_local_assets_present=${EXACT_BUILD_LOCAL_ASSETS_PRESENT:-unknown}"
    echo "service_file_inventory=$SERVICE_FILE_INVENTORY_FILE"
    echo "file_types_file=$FILE_TYPES_FILE"
    echo "exe_path=$EXE_PATH"
    echo "ntpi_path=$NTPI_PATH"
    echo "exe_strings_file=$EXE_STRINGS_FILE"
    echo "exe_markers_file=$EXE_MARKERS_FILE"
    echo "rawprogram_variants_file=$RAWPROGRAM_VARIANTS_FILE"
    echo "patch_variants_file=$PATCH_VARIANTS_FILE"
    echo "melf_variants_file=$MELF_VARIANTS_FILE"
    echo "service_package_manifests_file=$SERVICE_PACKAGE_MANIFESTS_FILE"
    echo "repo_manifests_file=$REPO_MANIFESTS_FILE"
    echo "first_write_partitions_file=$FIRST_WRITE_PARTITIONS_FILE"
    echo "first_write_partition_hits_file=$FIRST_WRITE_PARTITION_HITS_FILE"
    echo "ntpi_archive_probe_file=$NTPI_ARCHIVE_PROBE_FILE"
    echo "ntpi_archive_probe_method=$NTPI_ARCHIVE_PROBE_METHOD"
    echo "ntpi_archive_enumerable=$NTPI_ARCHIVE_ENUMERABLE"
    echo "exe_loadbinarybyntpi_marker=$EXE_LOADBINARY_MARKER"
    echo "exe_readback_marker=$EXE_READBACK_MARKER"
    echo "exe_partition_parse_markers=$EXE_PARTITION_PARSE_MARKERS"
    echo "exe_no_persist_variant_present=$EXE_NO_PERSIST_VARIANT_PRESENT"
    echo "rawprogram_variant_count=$RAWPROGRAM_VARIANT_COUNT"
    echo "patch_variant_count=$PATCH_VARIANT_COUNT"
    echo "melf_variant_count=$MELF_VARIANT_COUNT"
    echo "rawprogram_variants=$(join_lines "$RAWPROGRAM_VARIANTS_FILE")"
    echo "patch_variants=$(join_lines "$PATCH_VARIANTS_FILE")"
    echo "melf_variants=$(join_lines "$MELF_VARIANTS_FILE")"
    echo "service_package_manifest_count=$SERVICE_PACKAGE_MANIFEST_COUNT"
    echo "repo_manifest_count=$REPO_MANIFEST_COUNT"
    echo "readable_manifest_surface_present=$READABLE_MANIFEST_SURFACE_PRESENT"
    echo "first_write_partition_hit_count=$FIRST_WRITE_PARTITION_HIT_COUNT"
    echo "first_write_partition_surface_present=$FIRST_WRITE_PARTITION_SURFACE_PRESENT"
    echo "oem_write_plan_reviewable=$OEM_WRITE_PLAN_REVIEWABLE"
    echo "next_step=$NEXT_STEP"
    echo "gaps_file=$GAPS_FILE"
    echo "gap_count=${#GAPS[@]}"
    echo "gaps=$(join_lines "$GAPS_FILE")"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

if [ -s "$GAPS_FILE" ]; then
    echo
    echo "Service-manifest surface gaps:"
    sed -n '1,200p' "$GAPS_FILE"
fi
