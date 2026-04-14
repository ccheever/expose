#!/bin/bash
# Expose OS Phase 0 — build a minimal ARM64 initramfs
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — step 0 uses a BusyBox shell initramfs as the first boot target
# @ref LLP 0099#stock-bootargs-clues — this device's stock path is effectively blind on serial and lacks framebuffer console support, so the initramfs needs to leave evidence in kmsg/pstore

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
PANIC_AFTER_SECONDS="${PANIC_AFTER_SECONDS:-15}"
EXTRA_INIT_PATHS="${EXTRA_INIT_PATHS:-}"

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

for cmd in sh ls cat echo mount mkdir mknod uname dmesg head sleep cut tr; do
    ln -sf busybox "$INITRAMFS_DIR/bin/$cmd"
done

for cmd in init reboot poweroff; do
    ln -sf ../bin/busybox "$INITRAMFS_DIR/sbin/$cmd"
done

cat >"$INITRAMFS_DIR/init" <<'EOF'
#!/bin/sh
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — the first success condition is reaching a shell with enough visibility to inspect display, input, and GPU bring-up
# @ref LLP 0099#stock-bootargs-clues — stock booting on this device is blind enough that Phase 0 needs explicit kmsg breadcrumbs
# @ref LLP 0099#stock-kernel-init-path-discriminator — reversible boot.img experiments can test alternate init paths by adding matching aliases inside the probe ramdisk

PANIC_AFTER_SECONDS="__PANIC_AFTER_SECONDS__"

log() {
    echo "EXPOSE: $*"
    if [ -w /dev/kmsg ]; then
        echo "<6>EXPOSE: $*" >/dev/kmsg
    fi
}

mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mount -t tmpfs tmpfs /tmp

log "phase0 initramfs entered"
log "kernel=$(uname -r)"
log "machine=$(uname -m)"

if [ -r /proc/cmdline ]; then
    log "cmdline=$(cat /proc/cmdline)"
fi

if [ -r /proc/sys/kernel/tainted ]; then
    log "taint=$(cat /proc/sys/kernel/tainted)"
fi

if [ -r /proc/cpuinfo ]; then
    head -10 /proc/cpuinfo 2>/dev/null | while IFS= read -r line; do
        log "cpuinfo $line"
    done
fi

if [ -d /sys/class/drm ]; then
    ls /sys/class/drm 2>/dev/null | while IFS= read -r line; do
        log "drm $line"
    done
else
    log "drm unavailable"
fi

if [ -r /proc/bus/input/devices ]; then
    head -40 /proc/bus/input/devices 2>/dev/null | while IFS= read -r line; do
        log "input $line"
    done
fi

if [ -d /sys/class/gpu ]; then
    ls /sys/class/gpu 2>/dev/null | while IFS= read -r line; do
        log "gpu $line"
    done
elif [ -d /sys/bus/platform/drivers/adreno ]; then
    ls /sys/bus/platform/drivers/adreno 2>/dev/null | while IFS= read -r line; do
        log "gpu $line"
    done
else
    log "gpu unavailable"
fi

log "sleeping ${PANIC_AFTER_SECONDS}s before intentional panic for pstore capture"
/bin/sleep "${PANIC_AFTER_SECONDS}"
log "triggering intentional panic via sysrq"
echo c >/proc/sysrq-trigger

log "sysrq panic did not trigger; dropping to shell"
exec /bin/sh
EOF

sed -i "s/__PANIC_AFTER_SECONDS__/$PANIC_AFTER_SECONDS/" "$INITRAMFS_DIR/init"

chmod 0755 "$INITRAMFS_DIR/init"

if [ -n "$EXTRA_INIT_PATHS" ]; then
    OLD_IFS="$IFS"
    IFS=',:'
    for extra_path in $EXTRA_INIT_PATHS; do
        IFS="$OLD_IFS"

        if [ -z "$extra_path" ] || [ "$extra_path" = "/init" ]; then
            continue
        fi

        if [ "${extra_path#/}" = "$extra_path" ]; then
            echo "ERROR: EXTRA_INIT_PATHS entries must be absolute paths: $extra_path" >&2
            exit 1
        fi

        extra_target="$INITRAMFS_DIR$extra_path"
        mkdir -p "$(dirname "$extra_target")"
        # Keep alternate absolute init targets pointing at the same Phase 0 entrypoint.
        ln -sf init "$extra_target"
    done
    IFS="$OLD_IFS"
fi

echo "Packing initramfs to $OUTPUT_IMAGE"
(
    cd "$INITRAMFS_DIR"
    find . -print0 | cpio --null -o --format=newc | gzip -9 >"$OUTPUT_IMAGE"
)

echo "Created initramfs: $OUTPUT_IMAGE"
