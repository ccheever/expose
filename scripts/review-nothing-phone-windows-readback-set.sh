#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro Windows readback-set review
# @ref LLP 0109#remaining-gap — the missing silver-unit init_boot_a capture and any unstaged readback snapshots must be made explicit before treating Windows evidence as a restore set
# @ref LLP 0111#15-the-service-package-is-now-reviewable-as-a-local-opaque-candidate — service-package presence and readback-snapshot presence are separate questions and should be reviewed separately

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/review-nothing-phone-windows-readback-set.sh [--search-root /path/to/root] [--silver-label silver-20260414] [--pink-label pink-20260413]

Default search root:
  ./roms-etc

This review is local and read-only. It searches for staged Windows readback/log
snapshots such as:

  ReadBackFiles-silver-20260414
  LogFiles-silver-20260414
  ReadBackFiles-pink-20260413
  LogFiles-pink-20260413

and reports whether the expected silver slot-a readback set is actually staged
in the reachable workspace. ZIP archives are not inspected directly; extract the
snapshot directories under the search root first.
EOF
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

first_matching_dir() {
    local root="$1"
    local pattern="$2"

    find "$root" -type d -name "$pattern" 2>/dev/null | sort | head -1
}

collect_file_basenames() {
    local dir="$1"
    local output="$2"

    if [ -d "$dir" ]; then
        find "$dir" -type f 2>/dev/null | sed 's#.*/##' | sort >"$output"
    else
        : >"$output"
    fi
}

partition_present() {
    local partition="$1"
    local basename_file="$2"
    local pattern=""

    case "$partition" in
        gpt_main0)
            pattern='^ReadBack_COM3_[^_]+_PrimaryGPT_gpt_main0([._-]|$)'
            ;;
        gpt_backup0)
            pattern='^ReadBack_COM3_[^_]+_BackupGPT_gpt_backup0([._-]|$)'
            ;;
        metadata_1|metadata_2|metadata_3)
            pattern="^ReadBack_COM3_[^_]+_metadata_${partition}([._-]|$)"
            ;;
        misc)
            pattern='^ReadBack_COM3_[^_]+_misc_misc([._-]|$)'
            ;;
        *)
            pattern="^ReadBack_COM3_[^_]+_${partition}([._-]|$)"
            ;;
    esac

    if grep -E -q "$pattern" "$basename_file"; then
        printf 'yes\n'
    else
        printf 'no\n'
    fi
}

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"

SEARCH_ROOT_DEFAULT="$REPO_ROOT/roms-etc"
SILVER_LABEL_DEFAULT="silver-20260414"
PINK_LABEL_DEFAULT="pink-20260413"

SEARCH_ROOT="$SEARCH_ROOT_DEFAULT"
SILVER_LABEL="$SILVER_LABEL_DEFAULT"
PINK_LABEL="$PINK_LABEL_DEFAULT"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --search-root)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --search-root requires a path" >&2
                exit 1
            fi
            SEARCH_ROOT="$2"
            shift 2
            ;;
        --silver-label)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --silver-label requires a value" >&2
                exit 1
            fi
            SILVER_LABEL="$2"
            shift 2
            ;;
        --pink-label)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --pink-label requires a value" >&2
                exit 1
            fi
            PINK_LABEL="$2"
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

OUTPUT_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/firmware/nothing-4a-pro/windows-readback-review"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
GAPS_FILE="$OUTPUT_DIR/gaps.txt"
DISCOVERED_DIRS_FILE="$OUTPUT_DIR/discovered-dirs.txt"
SILVER_BASENAMES_FILE="$OUTPUT_DIR/silver-readback-basenames.txt"
PINK_BASENAMES_FILE="$OUTPUT_DIR/pink-readback-basenames.txt"
SILVER_PARTITION_STATUS_FILE="$OUTPUT_DIR/silver-slot-a-partition-status.txt"
SILVER_LOG_MARKERS_FILE="$OUTPUT_DIR/silver-log-markers.txt"
PINK_LOG_MARKERS_FILE="$OUTPUT_DIR/pink-log-markers.txt"

mkdir -p "$OUTPUT_DIR"
: >"$GAPS_FILE"
: >"$DISCOVERED_DIRS_FILE"
: >"$SILVER_PARTITION_STATUS_FILE"
: >"$SILVER_LOG_MARKERS_FILE"
: >"$PINK_LOG_MARKERS_FILE"

GAPS=()

SERVICE_PACKAGE_DIR=""
if [ -d "$SEARCH_ROOT" ]; then
    find "$SEARCH_ROOT" -type d \( -name 'ReadBackFiles-*' -o -name 'LogFiles-*' -o -name 'Nothing Phone(4a) Pro_25111Pro_release_user_ntpi_20260204_221542' \) 2>/dev/null | sort >"$DISCOVERED_DIRS_FILE"
    SERVICE_PACKAGE_DIR="$(first_matching_dir "$SEARCH_ROOT" 'Nothing Phone(4a) Pro_25111Pro_release_user_ntpi_20260204_221542')"
else
    append_gap "search root missing: $SEARCH_ROOT"
fi

SILVER_READBACK_DIR=""
SILVER_LOG_DIR=""
PINK_READBACK_DIR=""
PINK_LOG_DIR=""
if [ -d "$SEARCH_ROOT" ]; then
    SILVER_READBACK_DIR="$(first_matching_dir "$SEARCH_ROOT" "ReadBackFiles-*${SILVER_LABEL}*")"
    SILVER_LOG_DIR="$(first_matching_dir "$SEARCH_ROOT" "LogFiles-*${SILVER_LABEL}*")"
    PINK_READBACK_DIR="$(first_matching_dir "$SEARCH_ROOT" "ReadBackFiles-*${PINK_LABEL}*")"
    PINK_LOG_DIR="$(first_matching_dir "$SEARCH_ROOT" "LogFiles-*${PINK_LABEL}*")"
fi

SERVICE_PACKAGE_DIR_PRESENT="no"
if [ -n "$SERVICE_PACKAGE_DIR" ] && [ -d "$SERVICE_PACKAGE_DIR" ]; then
    SERVICE_PACKAGE_DIR_PRESENT="yes"
fi

SILVER_READBACK_DIR_PRESENT="no"
SILVER_LOG_DIR_PRESENT="no"
PINK_READBACK_DIR_PRESENT="no"
PINK_LOG_DIR_PRESENT="no"

if [ -n "$SILVER_READBACK_DIR" ] && [ -d "$SILVER_READBACK_DIR" ]; then
    SILVER_READBACK_DIR_PRESENT="yes"
else
    append_gap "silver readback directory is not staged in the reachable workspace"
fi
if [ -n "$SILVER_LOG_DIR" ] && [ -d "$SILVER_LOG_DIR" ]; then
    SILVER_LOG_DIR_PRESENT="yes"
else
    append_gap "silver log directory is not staged in the reachable workspace"
fi
if [ -n "$PINK_READBACK_DIR" ] && [ -d "$PINK_READBACK_DIR" ]; then
    PINK_READBACK_DIR_PRESENT="yes"
else
    append_gap "pink readback directory is not staged in the reachable workspace"
fi
if [ -n "$PINK_LOG_DIR" ] && [ -d "$PINK_LOG_DIR" ]; then
    PINK_LOG_DIR_PRESENT="yes"
else
    append_gap "pink log directory is not staged in the reachable workspace"
fi

collect_file_basenames "$SILVER_READBACK_DIR" "$SILVER_BASENAMES_FILE"
collect_file_basenames "$PINK_READBACK_DIR" "$PINK_BASENAMES_FILE"

if [ -d "$SILVER_LOG_DIR" ]; then
    find "$SILVER_LOG_DIR" -type f -print0 2>/dev/null |
        while IFS= read -r -d '' log_file; do
            grep -h 'ReadBack Partition Successfully' "$log_file" || true
        done | sort -u >"$SILVER_LOG_MARKERS_FILE"
fi
if [ -d "$PINK_LOG_DIR" ]; then
    find "$PINK_LOG_DIR" -type f -print0 2>/dev/null |
        while IFS= read -r -d '' log_file; do
            grep -h 'ReadBack Partition Successfully' "$log_file" || true
        done | sort -u >"$PINK_LOG_MARKERS_FILE"
fi

SILVER_REQUIRED_SLOT_A_PARTITIONS="boot_a init_boot_a vendor_boot_a dtbo_a vbmeta_a vbmeta_system_a vbmeta_vendor_a xbl_a xbl_config_a misc metadata_1 metadata_2 metadata_3 gpt_main0 gpt_backup0"
SILVER_REQUIRED_PRESENT_COUNT=0
SILVER_REQUIRED_TOTAL_COUNT=0
SILVER_INIT_BOOT_A_PRESENT="unknown"

if [ "$SILVER_READBACK_DIR_PRESENT" = "yes" ]; then
    for partition in $SILVER_REQUIRED_SLOT_A_PARTITIONS; do
        SILVER_REQUIRED_TOTAL_COUNT=$((SILVER_REQUIRED_TOTAL_COUNT + 1))
        present="$(partition_present "$partition" "$SILVER_BASENAMES_FILE")"
        if [ "$present" = "yes" ]; then
            SILVER_REQUIRED_PRESENT_COUNT=$((SILVER_REQUIRED_PRESENT_COUNT + 1))
        else
            append_gap "silver readback set is missing $partition"
        fi
        if [ "$partition" = "init_boot_a" ]; then
            SILVER_INIT_BOOT_A_PRESENT="$present"
        fi
        printf '%s=%s\n' "$partition" "$present" >>"$SILVER_PARTITION_STATUS_FILE"
    done
fi

SILVER_LOG_HAS_INIT_BOOT_A="no"
if grep -F -q 'init_boot_a' "$SILVER_LOG_MARKERS_FILE"; then
    SILVER_LOG_HAS_INIT_BOOT_A="yes"
fi

STATUS="silver-readback-set-complete"
if [ "$SILVER_READBACK_DIR_PRESENT" != "yes" ] || [ "$SILVER_LOG_DIR_PRESENT" != "yes" ] || [ "$PINK_READBACK_DIR_PRESENT" != "yes" ] || [ "$PINK_LOG_DIR_PRESENT" != "yes" ]; then
    STATUS="readback-snapshots-unstaged"
elif [ "$SILVER_REQUIRED_PRESENT_COUNT" -lt "$SILVER_REQUIRED_TOTAL_COUNT" ]; then
    STATUS="silver-readback-set-incomplete"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "status=$STATUS"
    echo "output_dir=$OUTPUT_DIR"
    echo "search_root=$SEARCH_ROOT"
    echo "service_package_dir_present=$SERVICE_PACKAGE_DIR_PRESENT"
    echo "service_package_dir=$SERVICE_PACKAGE_DIR"
    echo "silver_label=$SILVER_LABEL"
    echo "silver_readback_dir_present=$SILVER_READBACK_DIR_PRESENT"
    echo "silver_readback_dir=$SILVER_READBACK_DIR"
    echo "silver_log_dir_present=$SILVER_LOG_DIR_PRESENT"
    echo "silver_log_dir=$SILVER_LOG_DIR"
    echo "pink_label=$PINK_LABEL"
    echo "pink_readback_dir_present=$PINK_READBACK_DIR_PRESENT"
    echo "pink_readback_dir=$PINK_READBACK_DIR"
    echo "pink_log_dir_present=$PINK_LOG_DIR_PRESENT"
    echo "pink_log_dir=$PINK_LOG_DIR"
    echo "discovered_dirs_file=$DISCOVERED_DIRS_FILE"
    echo "silver_readback_basenames_file=$SILVER_BASENAMES_FILE"
    echo "pink_readback_basenames_file=$PINK_BASENAMES_FILE"
    echo "silver_slot_a_partition_status_file=$SILVER_PARTITION_STATUS_FILE"
    echo "silver_required_partition_count=$SILVER_REQUIRED_TOTAL_COUNT"
    echo "silver_required_partition_present_count=$SILVER_REQUIRED_PRESENT_COUNT"
    echo "silver_init_boot_a_present=$SILVER_INIT_BOOT_A_PRESENT"
    echo "silver_log_markers_file=$SILVER_LOG_MARKERS_FILE"
    echo "silver_log_has_init_boot_a=$SILVER_LOG_HAS_INIT_BOOT_A"
    echo "pink_log_markers_file=$PINK_LOG_MARKERS_FILE"
    echo "gaps_file=$GAPS_FILE"
    echo "gap_count=${#GAPS[@]}"
    echo "gaps=$(join_lines "$GAPS_FILE")"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

if [ -s "$GAPS_FILE" ]; then
    echo
    echo "Readback-set gaps:"
    sed -n '1,200p' "$GAPS_FILE"
fi
