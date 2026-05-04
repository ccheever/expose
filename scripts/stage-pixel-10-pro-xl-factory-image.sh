#!/bin/bash
# Expose OS - Pixel 10 Pro XL factory-image staging
# @ref LLP 0105#phase-0-stock-capture-and-restore-confidence — preserve the exact official restore artifacts locally before experiments so the Pixel path stays recoverable

set -euo pipefail

usage() {
    echo "Usage: $0 [--force] /path/to/pixel-factory-image.zip [expected-sha256-or-sha256-file]" >&2
}

FORCE="no"
while [ "$#" -gt 0 ]; do
    case "$1" in
        --force)
            FORCE="yes"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        --)
            shift
            break
            ;;
        -*)
            echo "ERROR: Unknown option: $1" >&2
            usage
            exit 1
            ;;
        *)
            break
            ;;
    esac
done

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    usage
    exit 1
fi

INPUT_PATH="$1"
EXPECTED_SHA_INPUT="${2:-}"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
PIXEL_FACTORY_SUBDIR="${PIXEL_FACTORY_SUBDIR:-pixel-10-pro-xl}"
FACTORY_ROOT="$EXPOSE_BUILD_ROOT/firmware/$PIXEL_FACTORY_SUBDIR/factory-images"
INPUT_BASENAME="$(basename "$INPUT_PATH")"
BUNDLE_NAME="${INPUT_BASENAME%.zip}"
OUTPUT_DIR="$FACTORY_ROOT/$BUNDLE_NAME"
ORIGINAL_DIR="$OUTPUT_DIR/original"
UNPACKED_DIR="$OUTPUT_DIR/unpacked"
IMAGES_DIR="$OUTPUT_DIR/images"
METADATA_FILE="$OUTPUT_DIR/staging-metadata.txt"
MANIFEST_FILE="$OUTPUT_DIR/SHA256SUMS.txt"
FOUND_IMAGE_COUNT=0
FLASH_ALL_COUNT=0
CHECKSUM_STATUS="unverified"
CHECKSUM_SOURCE="none"
OUTPUT_DIR_REPLACED="no"

cleanup_on_exit() {
    local rc="$1"
    if [ "$rc" -ne 0 ] && [ "$OUTPUT_DIR_REPLACED" = "yes" ]; then
        rm -rf "$OUTPUT_DIR"
    fi
}

trap 'cleanup_on_exit "$?"' EXIT

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

find_first_matching_file() {
    local search_root="$1"
    shift
    find "$search_root" -type f \( "$@" \) -print -quit 2>/dev/null || true
}

copy_if_present() {
    local source_file="$1"
    local target_name="$2"
    if [ -f "$source_file" ]; then
        cp -f "$source_file" "$IMAGES_DIR/$target_name"
    fi
}

require_command unzip

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{print $1}'
        return
    fi

    if command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{print $1}'
        return
    fi

    echo "ERROR: Missing required command: sha256sum or shasum" >&2
    exit 1
}

if [ ! -e "$INPUT_PATH" ]; then
    echo "ERROR: Input path not found: $INPUT_PATH" >&2
    exit 1
fi

resolve_expected_sha256() {
    if [ -n "$EXPECTED_SHA_INPUT" ]; then
        if [ -f "$EXPECTED_SHA_INPUT" ]; then
            grep -Eo '[0-9a-fA-F]{64}' "$EXPECTED_SHA_INPUT" | head -1 | tr 'A-F' 'a-f'
        else
            printf '%s\n' "$EXPECTED_SHA_INPUT" | tr 'A-F' 'a-f'
        fi
        return
    fi

    if [ -f "${INPUT_PATH}.sha256" ]; then
        grep -Eo '[0-9a-fA-F]{64}' "${INPUT_PATH}.sha256" | head -1 | tr 'A-F' 'a-f'
        return
    fi

    if [ -f "${INPUT_PATH}.sha256sum" ]; then
        grep -Eo '[0-9a-fA-F]{64}' "${INPUT_PATH}.sha256sum" | head -1 | tr 'A-F' 'a-f'
        return
    fi

    return 0
}

resolve_expected_sha256_prefix() {
    if [ -n "$EXPECTED_SHA_INPUT" ] || [ -f "${INPUT_PATH}.sha256" ] || [ -f "${INPUT_PATH}.sha256sum" ]; then
        return 0
    fi

    printf '%s\n' "$INPUT_BASENAME" |
        sed -n 's/.*-factory-\([0-9a-fA-F]\{8,64\}\)\.zip$/\1/p' |
        tr 'A-F' 'a-f'
}

record_flash_all_paths() {
    find "$UNPACKED_DIR" -type f \( -name 'flash-all.sh' -o -name 'flash-all.bat' \) -print | sort >"$OUTPUT_DIR/flash-all-paths.txt"
    FLASH_ALL_COUNT="$(wc -l <"$OUTPUT_DIR/flash-all-paths.txt" | tr -d ' ')"
}

copy_first_metadata_file() {
    local metadata_name="$1"
    local metadata_path
    metadata_path="$(find_first_matching_file "$UNPACKED_DIR" -name "$metadata_name")"
    if [ -n "$metadata_path" ]; then
        cp -f "$metadata_path" "$OUTPUT_DIR/$metadata_name"
    fi
}

write_sha256_manifest() {
    local relpath normalized_relpath

    : >"$MANIFEST_FILE"
    while IFS= read -r -d '' relpath; do
        local fullpath checksum
        normalized_relpath="${relpath#./}"
        fullpath="$OUTPUT_DIR/$normalized_relpath"
        checksum="$(sha256_file "$fullpath")"
        printf '%s  ./%s\n' "$checksum" "$normalized_relpath" >>"$MANIFEST_FILE"
    done < <(
        cd "$OUTPUT_DIR"
        find . -type f ! -name "$(basename "$MANIFEST_FILE")" -print0 | sort -z
    )
}

if [ -e "$OUTPUT_DIR" ]; then
    if [ "$FORCE" != "yes" ]; then
        echo "ERROR: Output directory already exists: $OUTPUT_DIR" >&2
        echo "Use --force to replace the staged bundle." >&2
        exit 1
    fi
    rm -rf "$OUTPUT_DIR"
fi
OUTPUT_DIR_REPLACED="yes"
mkdir -p "$ORIGINAL_DIR" "$UNPACKED_DIR" "$IMAGES_DIR"

if [ ! -f "$INPUT_PATH" ]; then
    echo "ERROR: Stage from the original Pixel factory-image zip, not an unpacked directory." >&2
    exit 1
fi

cp -f "$INPUT_PATH" "$ORIGINAL_DIR/$INPUT_BASENAME"

INPUT_SHA256="$(sha256_file "$INPUT_PATH")"
EXPECTED_SHA256="$(resolve_expected_sha256 || true)"
EXPECTED_SHA256_PREFIX="$(resolve_expected_sha256_prefix || true)"

if [ -n "${EXPECTED_SHA256:-}" ]; then
    if [ "$INPUT_SHA256" != "$EXPECTED_SHA256" ]; then
        echo "ERROR: SHA256 mismatch for $INPUT_PATH" >&2
        echo "Expected: $EXPECTED_SHA256" >&2
        echo "Actual:   $INPUT_SHA256" >&2
        exit 1
    fi
    CHECKSUM_STATUS="verified"
    CHECKSUM_SOURCE="full-sha256"
elif [ -n "${EXPECTED_SHA256_PREFIX:-}" ]; then
    if [ "${INPUT_SHA256#"$EXPECTED_SHA256_PREFIX"}" = "$INPUT_SHA256" ]; then
        echo "ERROR: SHA256 prefix mismatch for $INPUT_PATH" >&2
        echo "Expected prefix: $EXPECTED_SHA256_PREFIX" >&2
        echo "Actual SHA256:   $INPUT_SHA256" >&2
        exit 1
    fi
    CHECKSUM_STATUS="prefix-verified"
    CHECKSUM_SOURCE="filename-prefix"
else
    echo "ERROR: Missing expected SHA256 for $INPUT_PATH" >&2
    echo "Pass Google's published SHA256 as the second argument, provide a sidecar .sha256/.sha256sum file," >&2
    echo "or use a Google-style factory-image filename with an embedded SHA256 prefix." >&2
    exit 1
fi

unzip -q "$INPUT_PATH" -d "$UNPACKED_DIR"

INNER_IMAGE_ZIP="$(find_first_matching_file "$UNPACKED_DIR" -name 'image-*.zip')"
if [ -n "$INNER_IMAGE_ZIP" ]; then
    if unzip -tqq "$INNER_IMAGE_ZIP" >/dev/null 2>&1; then
        mkdir -p "$UNPACKED_DIR/image"
        unzip -q "$INNER_IMAGE_ZIP" -d "$UNPACKED_DIR/image"
    else
        echo "WARNING: Found inner image bundle but could not validate it as a zip: $INNER_IMAGE_ZIP" >&2
    fi
fi

SEARCH_ROOTS=("$UNPACKED_DIR")
if [ -d "$UNPACKED_DIR/image" ]; then
    SEARCH_ROOTS+=("$UNPACKED_DIR/image")
fi

for root in "${SEARCH_ROOTS[@]}"; do
    for image_name in \
        boot.img \
        init_boot.img \
        vendor_boot.img \
        vendor_kernel_boot.img \
        dtbo.img \
        super.img \
        vbmeta.img \
        vbmeta_system.img \
        vbmeta_vendor.img
    do
        IMAGE_PATH="$(find_first_matching_file "$root" -name "$image_name")"
        if [ -n "$IMAGE_PATH" ]; then
            copy_if_present "$IMAGE_PATH" "$image_name"
            FOUND_IMAGE_COUNT=$((FOUND_IMAGE_COUNT + 1))
        fi
    done

    for prefix in bootloader radio; do
        IMAGE_PATH="$(find_first_matching_file "$root" -name "${prefix}-*.img")"
        if [ -n "$IMAGE_PATH" ]; then
            copy_if_present "$IMAGE_PATH" "$(basename "$IMAGE_PATH")"
            FOUND_IMAGE_COUNT=$((FOUND_IMAGE_COUNT + 1))
        fi
    done
done

record_flash_all_paths
copy_first_metadata_file android-info.txt
copy_first_metadata_file fastboot-info.txt

if [ "$FOUND_IMAGE_COUNT" -eq 0 ] && [ "$FLASH_ALL_COUNT" -eq 0 ]; then
    echo "ERROR: Staged bundle does not look like a usable Pixel factory image." >&2
    echo "No flash-all script and no boot-critical images were found under $UNPACKED_DIR" >&2
    exit 1
fi

{
    echo "input_path=$INPUT_PATH"
    echo "bundle_name=$BUNDLE_NAME"
    if [ -n "${INPUT_SHA256:-}" ]; then
        echo "input_sha256=$INPUT_SHA256"
    fi
    echo "checksum_status=$CHECKSUM_STATUS"
    echo "checksum_source=$CHECKSUM_SOURCE"
    if [ -n "${EXPECTED_SHA256:-}" ]; then
        echo "expected_sha256=$EXPECTED_SHA256"
    fi
    if [ -n "${EXPECTED_SHA256_PREFIX:-}" ]; then
        echo "expected_sha256_prefix=$EXPECTED_SHA256_PREFIX"
    fi
    echo "found_image_count=$FOUND_IMAGE_COUNT"
    echo "flash_all_count=$FLASH_ALL_COUNT"
} >"$METADATA_FILE"

write_sha256_manifest

echo "Staged factory image bundle at: $OUTPUT_DIR"
if [ "$CHECKSUM_STATUS" = "prefix-verified" ]; then
    echo "WARNING: Only the Google-style filename SHA256 prefix was verified." >&2
    echo "Use the full published Google SHA256 before treating this bundle as the active restore target." >&2
fi
if [ -d "$IMAGES_DIR" ]; then
    echo "Boot-critical images:"
    find "$IMAGES_DIR" -maxdepth 1 -type f | sort
fi
