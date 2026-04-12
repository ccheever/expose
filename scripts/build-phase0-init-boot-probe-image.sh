#!/bin/bash
# Expose OS Phase 0 — build a temporary init_boot image that wraps the stock Android init binary
# @ref LLP 0066#why-android-boot-images-for-boot-init_boot-vendor_boot — modern Android devices split boot metadata across boot, init_boot, and vendor_boot
# @ref LLP 0099#second-temporary-boot-probe — live testing showed that a transient boot.img can alter cmdline but does not replace the generic ramdisk on this device, so init_boot is the right control point for initramfs probes

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
IMAGES_DIR="$EXPOSE_BUILD_ROOT/images"
ARCHIVE_ROOT="${ARCHIVE_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635}"
STOCK_RAMDISK_IMAGE="${STOCK_RAMDISK_IMAGE:-$ARCHIVE_ROOT/unpacked/init_boot/ramdisk}"
BUSYBOX_BIN="${BUSYBOX_BIN:-$EXPOSE_BUILD_ROOT/busybox/busybox}"
WORK_DIR="${WORK_DIR:-$EXPOSE_BUILD_ROOT/rootfs/init_boot_probe}"
OVERLAY_DIR="$WORK_DIR/overlay"
ROOT_DIR="$WORK_DIR/root"
MERGED_RAMDISK="$WORK_DIR/merged-ramdisk.lz4"
OUTPUT_IMAGE="${OUTPUT_IMAGE:-$IMAGES_DIR/init_boot-expose-probe.img}"
MKBOOTIMG_PY="${MKBOOTIMG_PY:-$EXPOSE_BUILD_ROOT/mkbootimg/mkbootimg.py}"
HEADER_VERSION="${HEADER_VERSION:-4}"
STOCK_INIT_BACKUP_NAME="${STOCK_INIT_BACKUP_NAME:-init.expose-stock}"

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

require_command cpio
require_command lz4

if [ ! -f "$STOCK_RAMDISK_IMAGE" ]; then
    echo "ERROR: Stock init_boot ramdisk not found: $STOCK_RAMDISK_IMAGE" >&2
    echo "Unpack a stock FroggerPro boot bundle first." >&2
    exit 1
fi

if [ ! -x "$BUSYBOX_BIN" ]; then
    "$SCRIPT_DIR/build-phase0-initramfs.sh"
fi

if [ ! -x "$BUSYBOX_BIN" ]; then
    echo "ERROR: BusyBox binary not found: $BUSYBOX_BIN" >&2
    exit 1
fi

if [ -x "$MKBOOTIMG_PY" ]; then
    MKBOOTIMG=(python3 "$MKBOOTIMG_PY")
elif command -v mkbootimg >/dev/null 2>&1; then
    MKBOOTIMG=(mkbootimg)
else
    echo "ERROR: mkbootimg not found. Install it or set MKBOOTIMG_PY." >&2
    exit 1
fi

mkdir -p "$IMAGES_DIR" "$WORK_DIR"
rm -rf "$OVERLAY_DIR"
rm -rf "$ROOT_DIR"
rm -f "$WORK_DIR/merged.cpio" "$MERGED_RAMDISK"
mkdir -p "$ROOT_DIR"

(
    cd "$ROOT_DIR"
    set +e
    lz4 -dc "$STOCK_RAMDISK_IMAGE" | cpio -idmu --quiet
    status=$?
    set -e
    if [ "$status" -ne 0 ] && [ "$status" -ne 2 ]; then
        echo "ERROR: failed to extract stock init_boot ramdisk (cpio exit $status)" >&2
        exit "$status"
    fi
)

if [ ! -x "$ROOT_DIR/init" ]; then
    echo "ERROR: Stock ramdisk did not contain an executable /init" >&2
    exit 1
fi

mv "$ROOT_DIR/init" "$ROOT_DIR/$STOCK_INIT_BACKUP_NAME"

mkdir -p "$ROOT_DIR/bin"
install -m 0755 "$BUSYBOX_BIN" "$ROOT_DIR/bin/busybox"
for cmd in sh mount cat sleep mkdir ls touch grep echo; do
    ln -sf busybox "$ROOT_DIR/bin/$cmd"
done

cat >"$ROOT_DIR/init" <<EOF
#!/bin/sh
# @ref LLP 0099#third-temporary-boot-probe — a stable early-userspace hook on this device is more reliable when it wraps /init inside init_boot instead of depending on temporary boot cmdline overrides

PATH=/bin

mount -t proc proc /proc 2>/dev/null || true
mount -t sysfs sysfs /sys 2>/dev/null || true
mount -t devtmpfs devtmpfs /dev 2>/dev/null || true

log() {
    if [ -w /dev/kmsg ]; then
        echo "<6>EXPOSE-HOOK: $*" >/dev/kmsg
    fi
}

log "init wrapper entered"

if [ -r /proc/cmdline ]; then
    log "cmdline=$(cat /proc/cmdline)"
fi

if [ -x /$STOCK_INIT_BACKUP_NAME ]; then
    log "handoff target /$STOCK_INIT_BACKUP_NAME present"
else
    log "handoff target /$STOCK_INIT_BACKUP_NAME missing"
fi

(
    sleep 1
    log "background marker after 1s"
    sleep 4
    log "background marker after 5s"
    if [ -d /dev/block/by-name ]; then
        log "block by-name present"
    fi

    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        if grep -q ' /metadata ' /proc/mounts 2>/dev/null; then
            mkdir -p /metadata/expose 2>/dev/null || true
            echo "hook-ran" >/metadata/expose/init-wrapper-ran.txt 2>/dev/null || true
            log "metadata marker attempted"
            break
        fi
        sleep 1
    done

    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        if grep -q ' /data ' /proc/mounts 2>/dev/null; then
            mkdir -p /data/local/tmp 2>/dev/null || true
            echo "hook-ran" >/data/local/tmp/expose-init-wrapper-ran.txt 2>/dev/null || true
            log "data marker attempted"
            break
        fi
        sleep 1
    done
) &

exec /$STOCK_INIT_BACKUP_NAME "$@"
EOF

chmod 0755 "$ROOT_DIR/init"

(
    cd "$ROOT_DIR"
    find . -print0 | cpio --null -o --format=newc >"$WORK_DIR/merged.cpio"
)

lz4 -l -z -f "$WORK_DIR/merged.cpio" "$MERGED_RAMDISK" >/dev/null

echo "Building Android init_boot image:"
echo "  stock ramdisk: $STOCK_RAMDISK_IMAGE"
echo "  merged root:   $ROOT_DIR"
echo "  merged ramdisk: $MERGED_RAMDISK"
echo "  header:  v$HEADER_VERSION"
echo "  output:  $OUTPUT_IMAGE"

"${MKBOOTIMG[@]}" \
    --header_version "$HEADER_VERSION" \
    --ramdisk "$MERGED_RAMDISK" \
    --output "$OUTPUT_IMAGE"

sha256sum "$OUTPUT_IMAGE"
