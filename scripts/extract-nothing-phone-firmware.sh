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
# Usage: ./extract-nothing-phone-firmware.sh <path-to-stock-image>
#
# If no image is provided, the script will attempt to pull firmware
# directly from the phone via adb.

set -euo pipefail

FIRMWARE_DIR="$HOME/expose-build/firmware/nothing-4a-pro"
mkdir -p "$FIRMWARE_DIR"/{gpu,wifi,bluetooth,modem,dsp,boot,dtb}

echo "=== Nothing Phone (4a) Pro — Firmware Extraction ==="
echo "Output directory: $FIRMWARE_DIR"
echo ""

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

# --- Alternative: pull firmware directly from the phone via adb ---
extract_via_adb() {
    echo "[*] Extracting firmware via adb from connected device..."
    echo ""

    # Check adb connection
    if ! adb devices | grep -q "device$"; then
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
    adb pull /vendor/firmware/a7xx_gmu.bin "$FIRMWARE_DIR/gpu/" 2>/dev/null || true
    adb pull /vendor/firmware/a7xx_sqe.fw "$FIRMWARE_DIR/gpu/" 2>/dev/null || true
    adb pull /vendor/firmware/a7xx_zap.elf "$FIRMWARE_DIR/gpu/" 2>/dev/null || true
    # Also try generic paths
    adb shell "ls /vendor/firmware/a*" 2>/dev/null | while read -r f; do
        adb pull "$f" "$FIRMWARE_DIR/gpu/" 2>/dev/null || true
    done

    # WiFi firmware
    echo "    Pulling WiFi firmware..."
    adb pull /vendor/firmware/wlan/ "$FIRMWARE_DIR/wifi/" 2>/dev/null || true

    # Bluetooth firmware
    echo "    Pulling Bluetooth firmware..."
    adb shell "ls /vendor/firmware/bt*" 2>/dev/null | while read -r f; do
        adb pull "$f" "$FIRMWARE_DIR/bluetooth/" 2>/dev/null || true
    done

    # Modem firmware
    echo "    Pulling modem firmware..."
    adb pull /vendor/firmware_mnt/ "$FIRMWARE_DIR/modem/" 2>/dev/null || true
    adb pull /vendor/firmware/modem "$FIRMWARE_DIR/modem/" 2>/dev/null || true

    # DSP firmware
    echo "    Pulling DSP firmware..."
    adb pull /vendor/dsp/ "$FIRMWARE_DIR/dsp/" 2>/dev/null || true

    # Boot image (contains kernel and DTB)
    echo "    Pulling boot image..."
    BOOT_PARTITION=$(adb shell "readlink /dev/block/by-name/boot" 2>/dev/null || echo "")
    if [ -n "$BOOT_PARTITION" ]; then
        adb shell "dd if=$BOOT_PARTITION of=/data/local/tmp/boot.img bs=4096" 2>/dev/null || true
        adb pull /data/local/tmp/boot.img "$FIRMWARE_DIR/boot/" 2>/dev/null || true
        adb shell "rm /data/local/tmp/boot.img" 2>/dev/null || true
    else
        echo "    WARNING: Could not find boot partition. May need root access."
    fi

    # Device tree from /proc (if accessible)
    echo "    Pulling device tree from /proc..."
    adb pull /proc/device-tree/ "$FIRMWARE_DIR/dtb/proc-device-tree/" 2>/dev/null || true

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
    # Image path provided
    extract_from_image "$1"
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
find "$FIRMWARE_DIR" -type f | head -50
TOTAL_FILES=$(find "$FIRMWARE_DIR" -type f | wc -l)
echo ""
echo "Total files extracted: $TOTAL_FILES"
echo ""
if [ "$TOTAL_FILES" -eq 0 ]; then
    echo "WARNING: No files extracted. Possible causes:"
    echo "  - Phone needs root (adb) or USB debugging enabled"
    echo "  - Stock image format not recognized"
    echo "  - Firmware paths differ on this device"
    echo ""
    echo "Alternative: download the stock OTA from Nothing's site and re-run:"
    echo "  $0 <path-to-vendor.img>"
fi
echo ""
echo "Next steps:"
echo "  1. Copy firmware blobs to ~/expose-build/rootfs/lib/firmware/"
echo "  2. Reference the extracted DTB when writing the mainline device tree"
echo "  3. Check device-props.txt for hardware details (SoC, panel, touch controller)"
