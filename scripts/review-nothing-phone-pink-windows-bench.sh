#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro Pink Windows bench evidence review
# @ref LLP 0120#pinkwindows-recovery-and-installed-mode-bench - copied-back Windows bench evidence must prove recovery readiness without pretending same-boot control passed.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  ./scripts/review-nothing-phone-pink-windows-bench.sh [options]

Options:
  --zip PATH             Windows evidence zip from export-nothing-phone-pink-windows-bench-evidence.ps1.
  --search-root PATH     Root to search for copied-back Windows evidence.
                         Default: ./roms-etc
  --bench-dir PATH       Specific passive bench capture directory to review.
                         Default: all bundled captures for --zip, otherwise latest
                         under nothing-pink-windows-bench-state
  --drill-dir PATH       Specific persistent boot_a drill directory to review.
                         Default: latest under nothing-persistent-boot-drills
  --no-drill             Review passive bench readiness only.

This script is local and read-only. It reviews evidence copied back from the
Pink Windows bench; it does not use adb, fastboot, or NothingFlashTool.
EOF
}

append_gap() {
    local gap="$1"
    GAPS+=("$gap")
    printf '%s\n' "$gap" >>"$GAPS_FILE"
}

summary_value() {
    local file="$1"
    local key="$2"

    if [ ! -f "$file" ]; then
        printf '\n'
        return
    fi

    awk -v key="$key" '
        BEGIN { prefix = key "=" }
        index($0, prefix) == 1 {
            sub(/\r$/, "")
            print substr($0, length(prefix) + 1)
            exit
        }
    ' "$file"
}

sha256_file() {
    local file="$1"

    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$file" | awk '{ print $1 }'
        return
    fi
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$file" | awk '{ print $1 }'
        return
    fi
    printf '\n'
}

validate_zip_entries() {
    local file="$1"
    local entries bad

    if ! entries="$(unzip -Z1 "$file")"; then
        echo "ERROR: could not list zip entries: $file" >&2
        exit 1
    fi

    bad="$(printf '%s\n' "$entries" | awk '
        $0 ~ /^\// || $0 ~ /^[[:alpha:]]:/ || $0 ~ /(^|[\/\\])\.\.([\/\\]|$)/ {
            print
            exit
        }
    ')"
    if [ -n "$bad" ]; then
        echo "ERROR: refusing unsafe zip entry: $bad" >&2
        exit 1
    fi
}

extract_zip() {
    local file="$1"
    local dest="$2"
    local code entries

    if command -v bsdtar >/dev/null 2>&1; then
        bsdtar -xf "$file" -C "$dest"
        return
    fi

    set +e
    unzip -q "$file" -d "$dest"
    code="$?"
    set -e
    if [ "$code" -eq 0 ]; then
        return
    fi

    entries="$(unzip -Z1 "$file" 2>/dev/null || true)"
    if [ "$code" -eq 1 ] && printf '%s\n' "$entries" | grep -q '\\'; then
        return
    fi

    echo "ERROR: could not extract zip: $file" >&2
    exit "$code"
}

copy_if_present() {
    local src="$1"
    local dst="$2"

    if [ -f "$src" ]; then
        cp "$src" "$dst"
    fi
}

find_evidence_root() {
    local root="$1"
    local candidate

    if [ -d "$root/nothing-pink-windows-bench-state" ] || [ -d "$root/nothing-persistent-boot-drills" ]; then
        printf '%s\n' "$root"
        return
    fi

    candidate="$(
        find "$root" -mindepth 1 -maxdepth 4 -type d \
            \( -name "nothing-pink-windows-bench-state" -o -name "nothing-persistent-boot-drills" \) \
            -print 2>/dev/null |
            sort |
            head -1
    )"
    if [ -n "$candidate" ]; then
        dirname -- "$candidate"
        return
    fi

    printf '%s\n' "$root"
}

latest_child_dir() {
    local root="$1"
    local name="$2"
    local dir="$root/$name"

    if [ ! -d "$dir" ]; then
        printf '\n'
        return
    fi

    find "$dir" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort | tail -1
}

list_child_dirs() {
    local root="$1"
    local name="$2"
    local dir="$root/$name"

    if [ ! -d "$dir" ]; then
        return
    fi

    find "$dir" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort
}

copy_review_context_files() {
    local root="$1"
    local manifest="$root/manifest.txt"
    local listing="$root/service-tool-dir-listing.txt"

    printf 'context.manifest.path=%s\n' "$manifest" >>"$DETAILS_FILE"
    printf 'context.manifest.present=%s\n' "$([ -f "$manifest" ] && echo True || echo False)" >>"$DETAILS_FILE"
    copy_if_present "$manifest" "$OUTPUT_DIR/export-manifest.txt"

    printf 'context.service_tool_listing.path=%s\n' "$listing" >>"$DETAILS_FILE"
    printf 'context.service_tool_listing.present=%s\n' "$([ -f "$listing" ] && echo True || echo False)" >>"$DETAILS_FILE"
    copy_if_present "$listing" "$OUTPUT_DIR/service-tool-dir-listing.txt"
}

apply_manifest_defaults() {
    local root="$1"
    local manifest="$root/manifest.txt"
    local manifest_review_mode

    if [ ! -f "$manifest" ]; then
        return
    fi

    MANIFEST_NO_DRILL="$(summary_value "$manifest" "no_drill")"
    manifest_review_mode="$(summary_value "$manifest" "review_mode")"
    printf 'context.manifest.no_drill=%s\n' "$MANIFEST_NO_DRILL" >>"$DETAILS_FILE"
    printf 'context.manifest.review_mode=%s\n' "$manifest_review_mode" >>"$DETAILS_FILE"
    if [ "$NO_DRILL" != "yes" ] && bool_is_true "$MANIFEST_NO_DRILL"; then
        NO_DRILL="yes"
    fi
}

check_manifest_consistency() {
    local root="$1"
    local bundled_drill_dir

    if ! bool_is_true "$MANIFEST_NO_DRILL"; then
        return
    fi

    bundled_drill_dir="$(latest_child_dir "$root" "nothing-persistent-boot-drills")"
    printf 'context.bundled_drill_dir=%s\n' "$bundled_drill_dir" >>"$DETAILS_FILE"
    if [ -n "$bundled_drill_dir" ]; then
        append_gap "manifest no_drill=True but drill evidence is bundled: $bundled_drill_dir"
    fi
}

bool_is_true() {
    case "$1" in
        True|true|1|yes|Yes)
            return 0
            ;;
        *)
            return 1
            ;;
    esac
}

bool_is_false() {
    case "$1" in
        False|false|0|no|No|"")
            return 0
            ;;
        *)
            return 1
            ;;
    esac
}

require_summary_value() {
    local label="$1"
    local file="$2"
    local key="$3"
    local expected="$4"
    local value

    value="$(summary_value "$file" "$key")"
    printf '%s.%s=%s\n' "$label" "$key" "$value" >>"$DETAILS_FILE"
    if [ "$value" != "$expected" ]; then
        append_gap "$label $key expected $expected got ${value:-<empty>}"
    fi
}

require_present_true() {
    local label="$1"
    local file="$2"
    local prefix="$3"
    local value

    value="$(summary_value "$file" "$prefix.present")"
    printf '%s.%s.present=%s\n' "$label" "$prefix" "$value" >>"$DETAILS_FILE"
    if ! bool_is_true "$value"; then
        append_gap "$label $prefix is not present"
    fi
}

require_sha() {
    local label="$1"
    local file="$2"
    local prefix="$3"
    local expected="$4"
    local value

    value="$(summary_value "$file" "$prefix.sha256")"
    printf '%s.%s.sha256=%s\n' "$label" "$prefix" "$value" >>"$DETAILS_FILE"
    if [ -n "$expected" ] && [ "$value" != "$expected" ]; then
        append_gap "$label $prefix SHA-256 expected $expected got ${value:-<empty>}"
    fi
}

review_bench_summary() {
    local label="$1"
    local file="$2"

    if [ -z "$file" ]; then
        append_gap "$label capture directory not found under $SEARCH_ROOT/nothing-pink-windows-bench-state"
        return
    fi
    if [ ! -f "$file" ]; then
        append_gap "$label summary missing: $file"
        return
    fi

    copy_if_present "$file" "$OUTPUT_DIR/$label-summary.txt"
    require_summary_value "$label" "$file" "bench_role" "pink-windows-recovery-and-installed-mode-validation"
    require_summary_value "$label" "$file" "same_boot_control_attempted" "False"

    require_present_true "$label" "$file" "stock_boot_a"
    require_sha "$label" "$file" "stock_boot_a" "$EXPECTED_STOCK_BOOT_SHA256"
    require_present_true "$label" "$file" "stock_init_boot_a"
    require_sha "$label" "$file" "stock_init_boot_a" "$EXPECTED_STOCK_INIT_BOOT_SHA256"

    require_present_true "$label" "$file" "nothing_flash_tool_exe"
    require_present_true "$label" "$file" "flash_dll"
    require_present_true "$label" "$file" "image_checker_dll"
    require_present_true "$label" "$file" "ntpi_package"

    local observed_mode adb_state android_product android_serial android_boot_completed android_slot
    local pnp_edl pnp_adb pnp_fastboot fastboot_visible fastboot_getvars_skipped
    observed_mode="$(summary_value "$file" "observed_device_mode")"
    adb_state="$(summary_value "$file" "adb_state")"
    pnp_edl="$(summary_value "$file" "windows_pnp_edl_visible")"
    pnp_adb="$(summary_value "$file" "windows_pnp_adb_visible")"
    pnp_fastboot="$(summary_value "$file" "windows_pnp_fastboot_visible")"
    fastboot_visible="$(summary_value "$file" "fastboot_visible")"
    fastboot_getvars_skipped="$(summary_value "$file" "fastboot_getvars_skipped")"
    android_product="$(summary_value "$file" "android_product")"
    android_serial="$(summary_value "$file" "android_serialno")"
    android_boot_completed="$(summary_value "$file" "android_boot_completed")"
    android_slot="$(summary_value "$file" "android_slot_suffix")"
    printf '%s.observed_device_mode=%s\n' "$label" "$observed_mode" >>"$DETAILS_FILE"
    printf '%s.windows_pnp_edl_visible=%s\n' "$label" "$pnp_edl" >>"$DETAILS_FILE"
    printf '%s.windows_pnp_adb_visible=%s\n' "$label" "$pnp_adb" >>"$DETAILS_FILE"
    printf '%s.windows_pnp_fastboot_visible=%s\n' "$label" "$pnp_fastboot" >>"$DETAILS_FILE"
    printf '%s.fastboot_visible=%s\n' "$label" "$fastboot_visible" >>"$DETAILS_FILE"
    printf '%s.fastboot_getvars_skipped=%s\n' "$label" "$fastboot_getvars_skipped" >>"$DETAILS_FILE"
    printf '%s.adb_state=%s\n' "$label" "$adb_state" >>"$DETAILS_FILE"
    printf '%s.android_product=%s\n' "$label" "$android_product" >>"$DETAILS_FILE"
    printf '%s.android_serialno=%s\n' "$label" "$android_serial" >>"$DETAILS_FILE"
    printf '%s.android_boot_completed=%s\n' "$label" "$android_boot_completed" >>"$DETAILS_FILE"
    printf '%s.android_slot_suffix=%s\n' "$label" "$android_slot" >>"$DETAILS_FILE"

    case "$observed_mode" in
        android|fastboot|edl)
            ;;
        *)
            append_gap "$label observed_device_mode expected android, fastboot, or edl got ${observed_mode:-<empty>}"
            ;;
    esac

    if [ "$adb_state" = "device" ]; then
        if [ "$android_product" != "FroggerPro" ]; then
            append_gap "$label Android product expected FroggerPro got ${android_product:-<empty>}"
        fi
        if [ "$android_serial" != "$EXPECTED_SERIAL" ]; then
            append_gap "$label Android serial expected $EXPECTED_SERIAL got ${android_serial:-<empty>}"
        fi
        if [ "$android_boot_completed" != "1" ]; then
            append_gap "$label Android boot_completed expected 1 got ${android_boot_completed:-<empty>}"
        fi
        if [ "$android_slot" != "_a" ]; then
            append_gap "$label Android slot expected _a got ${android_slot:-<empty>}"
        fi
    fi
}

review_drill_summary() {
    local file="$1"

    if [ "$NO_DRILL" = "yes" ]; then
        return
    fi

    if [ -z "$file" ]; then
        append_gap "drill directory not found under $SEARCH_ROOT/nothing-persistent-boot-drills"
        return
    fi
    if [ ! -f "$file" ]; then
        append_gap "drill summary missing: $file"
        return
    fi

    copy_if_present "$file" "$OUTPUT_DIR/drill-summary.txt"
    require_summary_value "drill" "$file" "bench_role" "pink-windows-installed-mode-validation"
    require_summary_value "drill" "$file" "same_boot_control_attempted" "False"
    require_summary_value "drill" "$file" "status" "passed"

    local stock_sha stock_path restore_ok post_restore_kernel
    stock_sha="$(summary_value "$file" "stock_boot_a.sha256")"
    stock_path="$(summary_value "$file" "stock_boot_a.path")"
    restore_ok="$(summary_value "$file" "restore_boot_ok")"
    post_restore_kernel="$(summary_value "$file" "post_restore_kernel")"
    printf 'drill.stock_boot_a.path=%s\n' "$stock_path" >>"$DETAILS_FILE"
    printf 'drill.stock_boot_a.sha256=%s\n' "$stock_sha" >>"$DETAILS_FILE"
    printf 'drill.restore_boot_ok=%s\n' "$restore_ok" >>"$DETAILS_FILE"
    printf 'drill.post_restore_kernel=%s\n' "$post_restore_kernel" >>"$DETAILS_FILE"

    if [ "$stock_sha" != "$EXPECTED_STOCK_BOOT_SHA256" ]; then
        append_gap "drill stock_boot_a SHA-256 expected $EXPECTED_STOCK_BOOT_SHA256 got ${stock_sha:-<empty>}"
    fi
    if [ -n "$restore_ok" ] && ! bool_is_true "$restore_ok"; then
        append_gap "drill restore_boot_ok is not true"
    fi
    if [ -n "$post_restore_kernel" ] && [[ "$post_restore_kernel" != *"kleaf@build-host"* ]]; then
        append_gap "drill post-restore kernel does not show kleaf@build-host"
    fi
}

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"

SEARCH_ROOT="$REPO_ROOT/roms-etc"
SEARCH_ROOT_SET="no"
BENCH_DIR=""
DRILL_DIR=""
NO_DRILL="no"
ZIP_PATH=""
ZIP_SHA256=""
ZIP_EXTRACT_DIR=""
MANIFEST_NO_DRILL=""
BENCH_DIRS=()
BENCH_SUMMARIES=()
EXPECTED_SERIAL="${EXPECTED_SERIAL:-003163628001520}"
EXPECTED_STOCK_BOOT_SHA256="${EXPECTED_STOCK_BOOT_SHA256:-ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87}"
EXPECTED_STOCK_INIT_BOOT_SHA256="${EXPECTED_STOCK_INIT_BOOT_SHA256:-2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --zip)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --zip requires a path" >&2
                exit 1
            fi
            ZIP_PATH="$2"
            shift 2
            ;;
        --search-root)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --search-root requires a path" >&2
                exit 1
            fi
            SEARCH_ROOT="$2"
            SEARCH_ROOT_SET="yes"
            shift 2
            ;;
        --bench-dir)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --bench-dir requires a path" >&2
                exit 1
            fi
            BENCH_DIR="$2"
            shift 2
            ;;
        --drill-dir)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --drill-dir requires a path" >&2
                exit 1
            fi
            DRILL_DIR="$2"
            shift 2
            ;;
        --no-drill)
            NO_DRILL="yes"
            shift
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

if [ -n "$ZIP_PATH" ]; then
    if [ "$SEARCH_ROOT_SET" = "yes" ] || [ -n "$BENCH_DIR" ] || [ -n "$DRILL_DIR" ]; then
        echo "ERROR: --zip cannot be combined with --search-root, --bench-dir, or --drill-dir" >&2
        exit 1
    fi
    if [ ! -f "$ZIP_PATH" ]; then
        echo "ERROR: --zip path is not a file: $ZIP_PATH" >&2
        exit 1
    fi
    if ! command -v unzip >/dev/null 2>&1; then
        echo "ERROR: unzip is required for --zip review" >&2
        exit 1
    fi
fi

OUTPUT_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}/firmware/nothing-4a-pro/pink-windows-bench-review"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
GAPS_FILE="$OUTPUT_DIR/gaps.txt"
DETAILS_FILE="$OUTPUT_DIR/details.txt"

mkdir -p "$OUTPUT_DIR"
: >"$GAPS_FILE"
: >"$DETAILS_FILE"
GAPS=()

if [ -n "$ZIP_PATH" ]; then
    ZIP_PATH="$(CDPATH= cd -- "$(dirname -- "$ZIP_PATH")" && pwd)/$(basename -- "$ZIP_PATH")"
    ZIP_SHA256="$(sha256_file "$ZIP_PATH")"
    ZIP_EXTRACT_DIR="$OUTPUT_DIR/extracted-evidence"
    mkdir -p "$ZIP_EXTRACT_DIR"
    validate_zip_entries "$ZIP_PATH"
    extract_zip "$ZIP_PATH" "$ZIP_EXTRACT_DIR"
    SEARCH_ROOT="$(find_evidence_root "$ZIP_EXTRACT_DIR")"
fi

copy_review_context_files "$SEARCH_ROOT"
apply_manifest_defaults "$SEARCH_ROOT"
check_manifest_consistency "$SEARCH_ROOT"

if [ -n "$BENCH_DIR" ]; then
    BENCH_DIRS+=("$BENCH_DIR")
elif [ -n "$ZIP_PATH" ]; then
    while IFS= read -r dir; do
        BENCH_DIRS+=("$dir")
    done < <(list_child_dirs "$SEARCH_ROOT" "nothing-pink-windows-bench-state")
else
    BENCH_DIR="$(latest_child_dir "$SEARCH_ROOT" "nothing-pink-windows-bench-state")"
    if [ -n "$BENCH_DIR" ]; then
        BENCH_DIRS+=("$BENCH_DIR")
    fi
fi
if [ "$NO_DRILL" != "yes" ] && [ -z "$DRILL_DIR" ]; then
    DRILL_DIR="$(latest_child_dir "$SEARCH_ROOT" "nothing-persistent-boot-drills")"
fi

DRILL_SUMMARY=""
if [ -n "$DRILL_DIR" ]; then
    DRILL_SUMMARY="$DRILL_DIR/summary.txt"
fi

if [ "${#BENCH_DIRS[@]}" -eq 0 ]; then
    review_bench_summary "bench" ""
else
    for i in "${!BENCH_DIRS[@]}"; do
        label="bench$((i + 1))"
        BENCH_SUMMARIES+=("${BENCH_DIRS[$i]}/summary.txt")
        review_bench_summary "$label" "${BENCH_DIRS[$i]}/summary.txt"
    done
fi
review_drill_summary "$DRILL_SUMMARY"

STATUS="passed"
if [ "${#GAPS[@]}" -gt 0 ]; then
    STATUS="needs-attention"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "status=$STATUS"
    echo "output_dir=$OUTPUT_DIR"
    echo "zip_path=$ZIP_PATH"
    echo "zip_sha256=$ZIP_SHA256"
    echo "zip_extract_dir=$ZIP_EXTRACT_DIR"
    echo "search_root=$SEARCH_ROOT"
    echo "bench_count=${#BENCH_DIRS[@]}"
    echo "bench_dirs=$(IFS=';'; echo "${BENCH_DIRS[*]}")"
    echo "bench_summaries=$(IFS=';'; echo "${BENCH_SUMMARIES[*]}")"
    echo "drill_dir=$DRILL_DIR"
    echo "drill_summary=$DRILL_SUMMARY"
    echo "no_drill=$NO_DRILL"
    echo "expected_serial=$EXPECTED_SERIAL"
    echo "expected_stock_boot_sha256=$EXPECTED_STOCK_BOOT_SHA256"
    echo "expected_stock_init_boot_sha256=$EXPECTED_STOCK_INIT_BOOT_SHA256"
    echo "gap_count=${#GAPS[@]}"
} >"$SUMMARY_FILE"

echo "Wrote Pink Windows bench review to: $OUTPUT_DIR"
echo "status=$STATUS"
if [ "$STATUS" != "passed" ]; then
    echo "gaps:"
    sed 's/^/  - /' "$GAPS_FILE"
fi
