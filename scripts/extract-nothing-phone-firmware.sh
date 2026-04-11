#!/bin/bash
# Expose OS — Nothing Phone (4a) Pro Firmware Extraction
#
# This script extracts firmware blobs and device tree from the stock
# Nothing Phone (4a) Pro Android image. These are needed to boot
# mainline Linux with working GPU, WiFi, Bluetooth, and modem.
#
# Prerequisites:
#   - Stock Android OTA or factory image for the Nothing Phone (4a) Pro
#   - The phone connected via USB with adb access (alternative path)
#   - Run on the build machine (Ubuntu 24.04)
#
# Usage: ./extract-nothing-phone-firmware.sh [path-to-vendor.img-or-image-dir]
#
# If no image is provided, the script will attempt to pull what it can
# directly from the phone via adb. On stock user builds, vendor firmware
# directories are often permission-gated, so the reliable fallback is an
# unpacked stock image directory containing vendor.img (and ideally boot.img,
# vendor_boot.img, and dtbo.img for reference).

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
FIRMWARE_DIR="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro"
mkdir -p "$FIRMWARE_DIR"/{gpu,wifi,bluetooth,modem,dsp,boot,dtb}

echo "=== Nothing Phone (4a) Pro — Firmware Extraction ==="
echo "Output directory: $FIRMWARE_DIR"
echo ""

note() {
    echo "$@"
}

find_first_matching_image() {
    local search_root="$1"
    shift
    find "$search_root" -maxdepth 3 -type f \( "$@" \) -print -quit 2>/dev/null || true
}

copy_reference_image() {
    local source_path="$1"
    local target_path="$2"
    if [ -f "$source_path" ]; then
        cp -f "$source_path" "$target_path"
        note "    Saved reference image: $target_path"
    fi
}

adb_pull_with_report() {
    local label="$1"
    local source_path="$2"
    local dest_path="$3"
    local log_file
    log_file="$(mktemp)"

    if adb pull "$source_path" "$dest_path" >"$log_file" 2>&1; then
        sed 's/^/    /' "$log_file"
        rm -f "$log_file"
        return 0
    fi

    if grep -q "Permission denied" "$log_file"; then
        note "    $label: permission denied over adb on this stock build."
    elif grep -q "does not exist" "$log_file"; then
        note "    $label: not present at $source_path."
    fi

    rm -f "$log_file"
    return 1
}

# --- Helper: extract from a mounted partition image ---
extract_from_image() {
    local MOUNT_DIR
    MOUNT_DIR=$(mktemp -d)
    local IMAGE_PATH="$1"

    echo "[*] Extracting firmware from image: $IMAGE_PATH"

    # Try to detect if it's a super.img (Android dynamic partitions)
    # or individual partition images
    if file "$IMAGE_PATH" | grep -q "Android sparse image"; then
        echo "    Converting sparse image to raw..."
        simg2img "$IMAGE_PATH" "${IMAGE_PATH}.raw"
        IMAGE_PATH="${IMAGE_PATH}.raw"
    fi

    # Mount vendor partition (most firmware lives here)
    echo "    Mounting image..."
    sudo mount -o ro,loop "$IMAGE_PATH" "$MOUNT_DIR" 2>/dev/null || {
        echo "    Could not mount directly. May need to extract from super.img first."
        echo "    See: https://wiki.postmarketos.org/wiki/Android_dynamic_partitions"
        rmdir "$MOUNT_DIR"
        return 1
    }

    # GPU firmware (Qualcomm Adreno)
    echo "    Extracting GPU firmware..."
    cp -v "$MOUNT_DIR"/lib/firmware/qcom/a*_*.{sqe,zap}* "$FIRMWARE_DIR/gpu/" 2>/dev/null || true
    cp -v "$MOUNT_DIR"/vendor/firmware/a*_*.* "$FIRMWARE_DIR/gpu/" 2>/dev/null || true
    cp -rv "$MOUNT_DIR"/vendor/firmware/gpu/ "$FIRMWARE_DIR/gpu/" 2>/dev/null || true

    # WiFi firmware (likely ath11k or ath12k for Qualcomm)
    echo "    Extracting WiFi firmware..."
    cp -rv "$MOUNT_DIR"/vendor/firmware/wlan/ "$FIRMWARE_DIR/wifi/" 2>/dev/null || true
    cp -rv "$MOUNT_DIR"/lib/firmware/ath1*/ "$FIRMWARE_DIR/wifi/" 2>/dev/null || true

    # Bluetooth firmware
    echo "    Extracting Bluetooth firmware..."
    cp -v "$MOUNT_DIR"/vendor/firmware/bt*.* "$FIRMWARE_DIR/bluetooth/" 2>/dev/null || true
    cp -rv "$MOUNT_DIR"/lib/firmware/qca/ "$FIRMWARE_DIR/bluetooth/" 2>/dev/null || true

    # Modem firmware
    echo "    Extracting modem firmware..."
    cp -rv "$MOUNT_DIR"/vendor/firmware_mnt/ "$FIRMWARE_DIR/modem/" 2>/dev/null || true
    cp -v "$MOUNT_DIR"/vendor/firmware/modem* "$FIRMWARE_DIR/modem/" 2>/dev/null || true

    # DSP firmware (Qualcomm ADSP, CDSP, etc.)
    echo "    Extracting DSP firmware..."
    cp -rv "$MOUNT_DIR"/vendor/dsp/ "$FIRMWARE_DIR/dsp/" 2>/dev/null || true
    cp -v "$MOUNT_DIR"/vendor/firmware/*dsp* "$FIRMWARE_DIR/dsp/" 2>/dev/null || true

    sudo umount "$MOUNT_DIR"
    rmdir "$MOUNT_DIR"
}

extract_from_path() {
    local INPUT_PATH="$1"

    if [ -d "$INPUT_PATH" ]; then
        note "[*] Scanning image directory: $INPUT_PATH"

        local VENDOR_IMG=""
        local BOOT_IMG=""
        local VENDOR_BOOT_IMG=""
        local DTBO_IMG=""

        VENDOR_IMG="$(find_first_matching_image "$INPUT_PATH" -name 'vendor.img' -o -name 'vendor_*.img' -o -name 'vendor*.img')"
        VENDOR_BOOT_IMG="$(find_first_matching_image "$INPUT_PATH" -name 'vendor_boot.img' -o -name 'vendor_boot*.img')"
        BOOT_IMG="$(find_first_matching_image "$INPUT_PATH" -name 'boot.img' -o -name 'boot_*.img' -o -name 'boot-*.img')"
        DTBO_IMG="$(find_first_matching_image "$INPUT_PATH" -name 'dtbo.img' -o -name 'dtbo*.img')"

        if [ -n "$VENDOR_IMG" ]; then
            extract_from_image "$VENDOR_IMG"
        else
            note "    WARNING: No vendor image found under $INPUT_PATH"
        fi

        [ -n "$BOOT_IMG" ] && copy_reference_image "$BOOT_IMG" "$FIRMWARE_DIR/boot/boot.img"
        [ -n "$VENDOR_BOOT_IMG" ] && copy_reference_image "$VENDOR_BOOT_IMG" "$FIRMWARE_DIR/boot/vendor_boot.img"
        [ -n "$DTBO_IMG" ] && copy_reference_image "$DTBO_IMG" "$FIRMWARE_DIR/dtb/stock.dtbo"
        return 0
    fi

    case "$(basename "$INPUT_PATH")" in
        boot*.img)
            copy_reference_image "$INPUT_PATH" "$FIRMWARE_DIR/boot/boot.img"
            return 0
            ;;
        vendor_boot*.img)
            copy_reference_image "$INPUT_PATH" "$FIRMWARE_DIR/boot/vendor_boot.img"
            return 0
            ;;
        dtbo*.img)
            copy_reference_image "$INPUT_PATH" "$FIRMWARE_DIR/dtb/stock.dtbo"
            return 0
            ;;
        *)
            extract_from_image "$INPUT_PATH"
            return 0
            ;;
    esac
}

# --- Alternative: pull firmware directly from the phone via adb ---
extract_via_adb() {
    echo "[*] Extracting firmware via adb from connected device..."
    echo ""

    # Check adb connection
    if ! adb get-state >/dev/null 2>&1; then
        echo "ERROR: No device found. Make sure:"
        echo "  1. USB debugging is enabled on the phone"
        echo "  2. The phone is connected via USB"
        echo "  3. You've authorized the computer on the phone"
        exit 1
    fi

    echo "    Device found: $(adb devices | grep 'device$' | awk '{print $1}')"
    echo ""

    # GPU firmware
    echo "    Pulling GPU firmware..."
    adb_pull_with_report "GPU firmware directory" /vendor/firmware/gpu/ "$FIRMWARE_DIR/gpu/" || true
    adb_pull_with_report "GPU firmware blob" /vendor/firmware/a7xx_gmu.bin "$FIRMWARE_DIR/gpu/" || true
    adb_pull_with_report "GPU firmware blob" /vendor/firmware/a7xx_sqe.fw "$FIRMWARE_DIR/gpu/" || true
    adb_pull_with_report "GPU firmware blob" /vendor/firmware/a7xx_zap.elf "$FIRMWARE_DIR/gpu/" || true

    # WiFi firmware
    echo "    Pulling WiFi firmware..."
    adb_pull_with_report "WiFi firmware directory" /vendor/firmware/wlan/ "$FIRMWARE_DIR/wifi/" || true

    # Bluetooth firmware
    echo "    Pulling Bluetooth firmware..."
    adb_pull_with_report "Bluetooth firmware directory" /vendor/firmware/qca/ "$FIRMWARE_DIR/bluetooth/" || true
    adb_pull_with_report "Bluetooth firmware blob" /vendor/firmware/bt_firmware.bin "$FIRMWARE_DIR/bluetooth/" || true

    # Modem firmware
    echo "    Pulling modem firmware..."
    adb_pull_with_report "Modem firmware directory" /vendor/firmware_mnt/ "$FIRMWARE_DIR/modem/" || true
    adb_pull_with_report "Modem firmware blob" /vendor/firmware/modem "$FIRMWARE_DIR/modem/" || true

    # DSP firmware
    echo "    Pulling DSP firmware..."
    adb_pull_with_report "DSP firmware directory" /vendor/dsp/ "$FIRMWARE_DIR/dsp/" || true

    # Boot image (contains kernel and DTB)
    echo "    Pulling boot image..."
    local ADB_UID=""
    ADB_UID="$(adb shell id -u 2>/dev/null | tr -d '\r' || true)"
    local BOOT_PARTITION=""
    BOOT_PARTITION="$(adb shell "readlink /dev/block/by-name/boot" 2>/dev/null | tr -d '\r' || true)"
    if [ "$ADB_UID" = "0" ] && [ -n "$BOOT_PARTITION" ]; then
        adb shell "dd if=$BOOT_PARTITION of=/data/local/tmp/boot.img bs=4096" 2>/dev/null || true
        adb pull /data/local/tmp/boot.img "$FIRMWARE_DIR/boot/" 2>/dev/null || true
        adb shell "rm /data/local/tmp/boot.img" 2>/dev/null || true
    else
        note "    Boot partition: not readable via unrooted adb on stock builds."
        note "    Supply boot.img from an unpacked OTA/factory image if you need DTB/header metadata."
    fi

    # Device tree from /proc (if accessible)
    echo "    Pulling device tree from /proc..."
    adb_pull_with_report "Device tree directory" /proc/device-tree/ "$FIRMWARE_DIR/dtb/proc-device-tree/" || true

    # Useful system info
    echo "    Pulling device info..."
    adb shell getprop > "$FIRMWARE_DIR/device-props.txt" 2>/dev/null || true
    adb shell cat /proc/cpuinfo > "$FIRMWARE_DIR/cpuinfo.txt" 2>/dev/null || true
    adb shell cat /proc/version > "$FIRMWARE_DIR/kernel-version.txt" 2>/dev/null || true
    adb shell lsmod > "$FIRMWARE_DIR/loaded-modules.txt" 2>/dev/null || true
    adb shell mount > "$FIRMWARE_DIR/mount-points.txt" 2>/dev/null || true
}

# --- Extract DTB from boot image ---
extract_dtb_from_boot() {
    local BOOT_IMG="$FIRMWARE_DIR/boot/boot.img"
    if [ ! -f "$BOOT_IMG" ]; then
        echo "[*] No boot image found, skipping DTB extraction."
        return
    fi

    echo "[*] Extracting DTB from boot image..."

    # Install unpackbootimg if not present
    if ! command -v unpack_bootimg &> /dev/null; then
        echo "    Installing boot image tools..."
        pip3 install mkbootimg 2>/dev/null || {
            echo "    WARNING: Could not install mkbootimg. Install manually:"
            echo "    pip3 install mkbootimg"
            return
        }
    fi

    # Unpack
    unpack_bootimg --boot_img "$BOOT_IMG" --out "$FIRMWARE_DIR/boot/unpacked/" 2>/dev/null || {
        echo "    WARNING: Could not unpack boot image. Format may be different."
        echo "    Try: python3 -m mkbootimg.unpack_bootimg --boot_img $BOOT_IMG"
        return
    }

    # DTB is usually appended to the kernel or in a separate dtb partition
    if [ -f "$FIRMWARE_DIR/boot/unpacked/dtb" ]; then
        cp "$FIRMWARE_DIR/boot/unpacked/dtb" "$FIRMWARE_DIR/dtb/stock.dtb"
        echo "    Extracted DTB to $FIRMWARE_DIR/dtb/stock.dtb"

        # Split concatenated DTBs if multiple are present
        if command -v fdtdump &> /dev/null; then
            echo "    Dumping DTB for reference..."
            fdtdump "$FIRMWARE_DIR/dtb/stock.dtb" > "$FIRMWARE_DIR/dtb/stock.dts" 2>/dev/null || true
        fi
    fi
}

# --- Main ---

if [ $# -ge 1 ]; then
    # Image path or unpacked image directory provided
    extract_from_path "$1"
else
    # No image — try adb
    extract_via_adb
fi

# Try to extract DTB from boot image
extract_dtb_from_boot

# --- Summary ---
echo ""
echo "=== Extraction complete ==="
echo ""
echo "Firmware directory: $FIRMWARE_DIR"
echo ""
echo "Contents:"
find "$FIRMWARE_DIR" -type f | sed -n '1,50p'
TOTAL_FILES=$(find "$FIRMWARE_DIR" -type f | wc -l)
echo ""
echo "Total files extracted: $TOTAL_FILES"
echo ""
if [ "$TOTAL_FILES" -eq 0 ]; then
    echo "WARNING: No files extracted. Possible causes:"
    echo "  - Stock user build blocks vendor firmware paths over adb"
    echo "  - Stock image format not recognized"
    echo "  - Firmware paths differ on this device"
    echo ""
    echo "Preferred fallback: unpack the stock OTA / factory image and re-run with:"
    echo "  $0 <path-to-image-directory>"
    echo "or at minimum:"
    echo "  $0 <path-to-vendor.img>"
fi
echo ""
echo "Next steps:"
echo "  1. Copy firmware blobs to ~/expose-build/rootfs/lib/firmware/"
echo "  2. Reference the extracted DTB when writing the mainline device tree"
echo "  3. Check device-props.txt for hardware details (SoC, panel, touch controller)"
