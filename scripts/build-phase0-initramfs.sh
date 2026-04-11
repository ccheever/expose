#!/bin/bash
# Expose OS Phase 0 — build a minimal ARM64 initramfs
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — step 0 uses a BusyBox shell initramfs as the first boot target

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
ROOTFS_DIR="$EXPOSE_BUILD_ROOT/rootfs"
INITRAMFS_DIR="$ROOTFS_DIR/initramfs"
IMAGES_DIR="$EXPOSE_BUILD_ROOT/images"
BUSYBOX_SRC_DIR="${BUSYBOX_SRC_DIR:-$EXPOSE_BUILD_ROOT/busybox}"
BUSYBOX_GIT_URL="${BUSYBOX_GIT_URL:-https://git.busybox.net/busybox}"
BUSYBOX_GIT_FALLBACK_URL="${BUSYBOX_GIT_FALLBACK_URL:-https://github.com/mirror/busybox.git}"
BUSYBOX_BIN="$BUSYBOX_SRC_DIR/busybox"
OUTPUT_IMAGE="$IMAGES_DIR/initramfs.cpio.gz"

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

require_command git
require_command make
require_command cpio
require_command gzip
require_command file
require_command aarch64-linux-gnu-gcc

mkdir -p "$ROOTFS_DIR" "$IMAGES_DIR"

if [ ! -d "$BUSYBOX_SRC_DIR/.git" ]; then
    echo "Cloning BusyBox into $BUSYBOX_SRC_DIR"
    if ! git clone "$BUSYBOX_GIT_URL" "$BUSYBOX_SRC_DIR"; then
        rm -rf "$BUSYBOX_SRC_DIR"
        echo "Primary BusyBox remote failed, retrying with fallback mirror"
        git clone "$BUSYBOX_GIT_FALLBACK_URL" "$BUSYBOX_SRC_DIR"
    fi
fi

echo "Building static ARM64 BusyBox"
(
    cd "$BUSYBOX_SRC_DIR"
    make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- defconfig >/dev/null
    sed -i \
        -e 's/^# CONFIG_STATIC is not set$/CONFIG_STATIC=y/' \
        -e 's/^CONFIG_TC=y$/# CONFIG_TC is not set/' \
        -e 's/^CONFIG_FEATURE_TC_INGRESS=y$/# CONFIG_FEATURE_TC_INGRESS is not set/' \
        .config
    make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- oldconfig </dev/null >/dev/null
    make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j"$(nproc)"
)

if [ ! -x "$BUSYBOX_BIN" ]; then
    echo "ERROR: BusyBox build did not produce $BUSYBOX_BIN" >&2
    exit 1
fi

if ! file "$BUSYBOX_BIN" | grep -q "statically linked"; then
    echo "ERROR: BusyBox is not statically linked; initramfs will not boot cleanly." >&2
    exit 1
fi

echo "Preparing initramfs tree at $INITRAMFS_DIR"
rm -rf "$INITRAMFS_DIR"
mkdir -p "$INITRAMFS_DIR"/{bin,sbin,dev,proc,sys,tmp,etc}

install -m 0755 "$BUSYBOX_BIN" "$INITRAMFS_DIR/bin/busybox"

for cmd in sh ls cat echo mount mkdir mknod uname dmesg head sleep; do
    ln -sf busybox "$INITRAMFS_DIR/bin/$cmd"
done

for cmd in init reboot poweroff; do
    ln -sf ../bin/busybox "$INITRAMFS_DIR/sbin/$cmd"
done

cat >"$INITRAMFS_DIR/init" <<'EOF'
#!/bin/sh
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — the first success condition is reaching a shell with enough visibility to inspect display, input, and GPU bring-up

echo "=== Expose OS Phase 0 ==="
echo

mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mount -t tmpfs tmpfs /tmp

echo "Kernel: $(uname -r)"
echo "Machine: $(uname -m)"
echo

echo "CPU:"
head -10 /proc/cpuinfo 2>/dev/null || true
echo

echo "DRM:"
ls /sys/class/drm 2>/dev/null || true
echo

echo "Input devices:"
head -40 /proc/bus/input/devices 2>/dev/null || true
echo

echo "GPU:"
ls /sys/class/gpu 2>/dev/null || ls /sys/bus/platform/drivers/adreno 2>/dev/null || true
echo

echo "Boot complete. Dropping to shell."
exec /bin/sh
EOF

chmod 0755 "$INITRAMFS_DIR/init"

echo "Packing initramfs to $OUTPUT_IMAGE"
(
    cd "$INITRAMFS_DIR"
    find . -print0 | cpio --null -o --format=newc | gzip -9 >"$OUTPUT_IMAGE"
)

echo "Created initramfs: $OUTPUT_IMAGE"
