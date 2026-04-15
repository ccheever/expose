#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro pink-unit restore write-set review
# @ref LLP 0106#phase-3-capture-pre-write-snapshots-and-approve-the-flash-plan - the first repair write needs a reviewable write set grounded in actual readbacks, not memory
# @ref LLP 0099#pink-init_boot_a-offline-readback-comparison - the pink init_boot_a payload is now identified exactly and should drive the first-write review

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: bash ./scripts/review-nothing-phone-pink-restore-write-set.sh [--pink-readback-dir /path] [--silver-readback-dir /path] [--analysis-summary /path] [--build-root /path]

Defaults:
  pink readbacks  -> ./roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260413
  silver readbacks -> ./roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414
  analysis summary -> latest summary under ~/expose-build/firmware/nothing-4a-pro/init-boot-readback-analysis/
  build root -> ~/expose-build

This review is fully offline and read-only. It compares the pink and silver
Windows readback sets, carries forward the exact pink init_boot_a delta from the
offline readback-analysis bundle, searches for exact-build local stock assets and
readable rawprogram/patch manifests, and emits a first-write recommendation.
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

sha256_file() {
    sha256sum "$1" | awk '{print $1}'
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

parse_summary_value() {
    local key="$1"
    local file="$2"
    sed -n "s/^${key}=//p" "$file" | head -1
}

latest_analysis_summary() {
    local root="$1"
    find "$root" -name summary.txt 2>/dev/null | sort | tail -1
}

find_partition_file() {
    local dir="$1"
    local partition="$2"
    local pattern=""

    case "$partition" in
        gpt_main0)
            pattern='PrimaryGPT_gpt_main0'
            ;;
        gpt_backup0)
            pattern='BackupGPT_gpt_backup0'
            ;;
        metadata_1|metadata_2|metadata_3)
            pattern="metadata_${partition}"
            ;;
        misc)
            pattern='misc_misc'
            ;;
        *)
            pattern="_${partition}"
            ;;
    esac

    find "$dir" -type f 2>/dev/null | grep -F "$pattern" | sort | head -1 || true
}

require_command find
require_command grep
require_command paste
require_command sed
require_command sha256sum
require_command sort
require_command awk
require_command wc

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"

PINK_READBACK_DIR_DEFAULT="$REPO_ROOT/roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-pink-20260413"
SILVER_READBACK_DIR_DEFAULT="$REPO_ROOT/roms-etc/NothingPhoneUnbrickFiles/ReadBackFiles-silver-20260414"
ANALYSIS_ROOT_DEFAULT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/init-boot-readback-analysis"
LIVE_BUILD_INCREMENTAL_DEFAULT="2601281407"

PINK_READBACK_DIR="$PINK_READBACK_DIR_DEFAULT"
SILVER_READBACK_DIR="$SILVER_READBACK_DIR_DEFAULT"
ANALYSIS_SUMMARY=""
LIVE_BUILD_INCREMENTAL="$LIVE_BUILD_INCREMENTAL_DEFAULT"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --pink-readback-dir)
            PINK_READBACK_DIR="$2"
            shift 2
            ;;
        --silver-readback-dir)
            SILVER_READBACK_DIR="$2"
            shift 2
            ;;
        --analysis-summary)
            ANALYSIS_SUMMARY="$2"
            shift 2
            ;;
        --build-root)
            EXPOSE_BUILD_ROOT="$2"
            shift 2
            ;;
        --live-build-incremental)
            LIVE_BUILD_INCREMENTAL="$2"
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

if [ -z "$ANALYSIS_SUMMARY" ]; then
    ANALYSIS_SUMMARY="$(latest_analysis_summary "$ANALYSIS_ROOT_DEFAULT")"
fi

require_dir "$PINK_READBACK_DIR"
require_dir "$SILVER_READBACK_DIR"
require_file "$ANALYSIS_SUMMARY"

OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/pink-restore-write-set-review"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
GAPS_FILE="$OUTPUT_DIR/gaps.txt"
PARTITION_STATUS_FILE="$OUTPUT_DIR/pink-vs-silver-partition-status.tsv"
SAME_FILE="$OUTPUT_DIR/pink-vs-silver-same.txt"
DIFFERENT_FILE="$OUTPUT_DIR/pink-vs-silver-different.txt"
PINK_ONLY_FILE="$OUTPUT_DIR/pink-vs-silver-pink-only.txt"
SILVER_ONLY_FILE="$OUTPUT_DIR/pink-vs-silver-silver-only.txt"
EXACT_BUILD_MATCHES_FILE="$OUTPUT_DIR/exact-build-local-matches.txt"
READABLE_MANIFESTS_FILE="$OUTPUT_DIR/readable-service-manifests.txt"
RECOMMENDED_FIRST_WRITE_FILE="$OUTPUT_DIR/recommended-first-write-set.txt"
DEFERRED_FIRST_WRITE_FILE="$OUTPUT_DIR/defer-or-preserve-first-pass.txt"

mkdir -p "$OUTPUT_DIR"
: >"$GAPS_FILE"
: >"$PARTITION_STATUS_FILE"
: >"$SAME_FILE"
: >"$DIFFERENT_FILE"
: >"$PINK_ONLY_FILE"
: >"$SILVER_ONLY_FILE"
: >"$RECOMMENDED_FIRST_WRITE_FILE"
: >"$DEFERRED_FIRST_WRITE_FILE"

GAPS=()

PARTITIONS="boot_a init_boot_a init_boot_b vendor_boot_a dtbo_a vbmeta_a vbmeta_system_a vbmeta_vendor_a xbl_a xbl_config_a misc metadata_1 metadata_2 metadata_3 gpt_main0 gpt_backup0"
SLOT_A_BOOT_CHAIN="boot_a init_boot_a vendor_boot_a dtbo_a vbmeta_a vbmeta_system_a vbmeta_vendor_a"
NON_BOOTCHAIN_STATE="metadata_1 metadata_2 metadata_3 gpt_main0 gpt_backup0"
DEFER_FIRST_PASS="xbl_a xbl_config_a misc metadata_1 metadata_2 metadata_3 gpt_main0 gpt_backup0"

PINK_ONLY_COUNT=0
DIFFERENT_COUNT=0
SLOT_A_NON_INIT_MATCH_COUNT=0
SLOT_A_NON_INIT_TOTAL=0

for partition in $PARTITIONS; do
    pink_file="$(find_partition_file "$PINK_READBACK_DIR" "$partition")"
    silver_file="$(find_partition_file "$SILVER_READBACK_DIR" "$partition")"
    pink_sha=""
    silver_sha=""
    status="both-missing"

    if [ -n "$pink_file" ]; then
        pink_sha="$(sha256_file "$pink_file")"
    fi
    if [ -n "$silver_file" ]; then
        silver_sha="$(sha256_file "$silver_file")"
    fi

    if [ -n "$pink_file" ] && [ -n "$silver_file" ]; then
        if [ "$pink_sha" = "$silver_sha" ]; then
            status="same"
            printf '%s\n' "$partition" >>"$SAME_FILE"
        else
            status="different"
            DIFFERENT_COUNT=$((DIFFERENT_COUNT + 1))
            printf '%s\n' "$partition" >>"$DIFFERENT_FILE"
        fi
    elif [ -n "$pink_file" ] && [ -z "$silver_file" ]; then
        status="pink-only"
        PINK_ONLY_COUNT=$((PINK_ONLY_COUNT + 1))
        printf '%s\n' "$partition" >>"$PINK_ONLY_FILE"
    elif [ -z "$pink_file" ] && [ -n "$silver_file" ]; then
        status="silver-only"
        printf '%s\n' "$partition" >>"$SILVER_ONLY_FILE"
    fi

    if [ "$partition" != "init_boot_a" ] && printf '%s\n' $SLOT_A_BOOT_CHAIN | grep -Fx -q "$partition"; then
        SLOT_A_NON_INIT_TOTAL=$((SLOT_A_NON_INIT_TOTAL + 1))
        if [ "$status" = "same" ]; then
            SLOT_A_NON_INIT_MATCH_COUNT=$((SLOT_A_NON_INIT_MATCH_COUNT + 1))
        fi
    fi

    printf '%s\tstatus=%s\tpink=%s\tsilver=%s\tpink_sha256=%s\tsilver_sha256=%s\n' \
        "$partition" "$status" "$pink_file" "$silver_file" "$pink_sha" "$silver_sha" >>"$PARTITION_STATUS_FILE"
done

find "$EXPOSE_BUILD_ROOT" -maxdepth 4 \( -type f -o -type d \) 2>/dev/null | grep -E "$LIVE_BUILD_INCREMENTAL|${LIVE_BUILD_INCREMENTAL:0:6}-${LIVE_BUILD_INCREMENTAL:6:4}|FroggerPro_B4\\.1-${LIVE_BUILD_INCREMENTAL:0:6}-${LIVE_BUILD_INCREMENTAL:6:4}" | sort >"$EXACT_BUILD_MATCHES_FILE" || true
find "$REPO_ROOT/roms-etc" -type f \( -name 'rawprogram*.xml' -o -name 'patch*.xml' \) 2>/dev/null | sort >"$READABLE_MANIFESTS_FILE" || true

ANALYSIS_OUTPUT_DIR="$(parse_summary_value output_dir "$ANALYSIS_SUMMARY")"
ANALYSIS_STATUS_PINK_MATCHES_PROBE="$(parse_summary_value pink_ramdisk_matches_probe "$ANALYSIS_SUMMARY")"
ANALYSIS_INIT_MATCHES_PROBE="$(parse_summary_value pink_init_matches_probe "$ANALYSIS_SUMMARY")"
ANALYSIS_STOCK_INIT_PRESERVED="$(parse_summary_value pink_init_expose_stock_matches_stock_init "$ANALYSIS_SUMMARY")"
ANALYSIS_BUILD_PROP_PRESERVED="$(parse_summary_value pink_build_prop_matches_stock "$ANALYSIS_SUMMARY")"
ANALYSIS_SNAPUSERD_RC_PRESERVED="$(parse_summary_value pink_snapuserd_rc_matches_stock "$ANALYSIS_SUMMARY")"
ANALYSIS_SNAPUSERD_RAMDISK_PRESERVED="$(parse_summary_value pink_snapuserd_ramdisk_matches_stock "$ANALYSIS_SUMMARY")"
ANALYSIS_FOOTER_MATCHES_STOCK="$(parse_summary_value pink_footer_matches_stock "$ANALYSIS_SUMMARY")"
ANALYSIS_WRAPPER_LITERAL_CMDLINE="$(parse_summary_value pink_wrapper_has_literal_boot_image_cmdline "$ANALYSIS_SUMMARY")"

printf '%s\n' $SLOT_A_BOOT_CHAIN >"$RECOMMENDED_FIRST_WRITE_FILE"
printf '%s\n' $DEFER_FIRST_PASS >"$DEFERRED_FIRST_WRITE_FILE"

EXACT_BUILD_LOCAL_ASSETS_PRESENT="no"
if [ -s "$EXACT_BUILD_MATCHES_FILE" ]; then
    EXACT_BUILD_LOCAL_ASSETS_PRESENT="yes"
else
    append_gap "no exact-build local stock assets for $LIVE_BUILD_INCREMENTAL were found under $EXPOSE_BUILD_ROOT"
fi

READABLE_SERVICE_MANIFESTS_PRESENT="no"
if [ -s "$READABLE_MANIFESTS_FILE" ]; then
    READABLE_SERVICE_MANIFESTS_PRESENT="yes"
else
    append_gap "no readable rawprogram*.xml or patch*.xml service manifests are staged under roms-etc"
fi

SLOT_A_NON_INIT_MATCHES_SILVER="no"
if [ "$SLOT_A_NON_INIT_MATCH_COUNT" -eq "$SLOT_A_NON_INIT_TOTAL" ] && [ "$SLOT_A_NON_INIT_TOTAL" -gt 0 ]; then
    SLOT_A_NON_INIT_MATCHES_SILVER="yes"
else
    append_gap "not all observed slot-a boot-chain partitions outside init_boot_a match the healthy silver readbacks"
fi

KNOWN_OVERWRITTEN_PARTITION="unknown"
if [ "$ANALYSIS_STATUS_PINK_MATCHES_PROBE" = "yes" ] && [ "$ANALYSIS_INIT_MATCHES_PROBE" = "yes" ]; then
    KNOWN_OVERWRITTEN_PARTITION="init_boot_a"
else
    append_gap "pink init_boot_a does not currently revalidate as the exact historical local probe payload"
fi

STATUS="restore-review-incomplete"
if [ "$KNOWN_OVERWRITTEN_PARTITION" = "init_boot_a" ] && [ "$SLOT_A_NON_INIT_MATCHES_SILVER" = "yes" ]; then
    STATUS="known-overwrite-adjacent-stock-only"
    if [ "$EXACT_BUILD_LOCAL_ASSETS_PRESENT" = "yes" ] && [ "$READABLE_SERVICE_MANIFESTS_PRESENT" = "yes" ]; then
        STATUS="known-overwrite-write-set-ready-for-human-review"
    fi
fi

{
    echo "timestamp_utc=$STAMP"
    echo "status=$STATUS"
    echo "output_dir=$OUTPUT_DIR"
    echo "pink_readback_dir=$PINK_READBACK_DIR"
    echo "silver_readback_dir=$SILVER_READBACK_DIR"
    echo "analysis_summary=$ANALYSIS_SUMMARY"
    echo "analysis_output_dir=$ANALYSIS_OUTPUT_DIR"
    echo "live_build_incremental=$LIVE_BUILD_INCREMENTAL"
    echo "known_overwritten_partition=$KNOWN_OVERWRITTEN_PARTITION"
    echo "pink_init_boot_payload_matches_historical_probe=$ANALYSIS_STATUS_PINK_MATCHES_PROBE"
    echo "pink_wrapper_init_matches_historical_probe=$ANALYSIS_INIT_MATCHES_PROBE"
    echo "pink_stock_init_backup_matches_stock_init=$ANALYSIS_STOCK_INIT_PRESERVED"
    echo "pink_build_prop_matches_stock=$ANALYSIS_BUILD_PROP_PRESERVED"
    echo "pink_snapuserd_rc_matches_stock=$ANALYSIS_SNAPUSERD_RC_PRESERVED"
    echo "pink_snapuserd_ramdisk_matches_stock=$ANALYSIS_SNAPUSERD_RAMDISK_PRESERVED"
    echo "pink_footer_matches_adjacent_stock=$ANALYSIS_FOOTER_MATCHES_STOCK"
    echo "pink_wrapper_has_literal_host_cmdline_bug=$ANALYSIS_WRAPPER_LITERAL_CMDLINE"
    echo "slot_a_non_init_matches_silver=$SLOT_A_NON_INIT_MATCHES_SILVER"
    echo "slot_a_non_init_match_count=$SLOT_A_NON_INIT_MATCH_COUNT"
    echo "slot_a_non_init_total=$SLOT_A_NON_INIT_TOTAL"
    echo "same_vs_silver=$(join_lines "$SAME_FILE")"
    echo "different_vs_silver=$(join_lines "$DIFFERENT_FILE")"
    echo "pink_only_vs_silver=$(join_lines "$PINK_ONLY_FILE")"
    echo "silver_only_vs_silver=$(join_lines "$SILVER_ONLY_FILE")"
    echo "exact_build_local_assets_present=$EXACT_BUILD_LOCAL_ASSETS_PRESENT"
    echo "exact_build_local_matches_file=$EXACT_BUILD_MATCHES_FILE"
    echo "readable_service_manifests_present=$READABLE_SERVICE_MANIFESTS_PRESENT"
    echo "readable_service_manifests_file=$READABLE_MANIFESTS_FILE"
    echo "recommended_first_write_set=$(join_lines "$RECOMMENDED_FIRST_WRITE_FILE")"
    echo "defer_or_preserve_first_pass=$(join_lines "$DEFERRED_FIRST_WRITE_FILE")"
    echo "partition_status_file=$PARTITION_STATUS_FILE"
    echo "gaps_file=$GAPS_FILE"
    echo "gap_count=${#GAPS[@]}"
    echo "gaps=$(join_lines "$GAPS_FILE")"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

if [ -s "$GAPS_FILE" ]; then
    echo
    echo "Restore write-set gaps:"
    sed -n '1,200p' "$GAPS_FILE"
fi
