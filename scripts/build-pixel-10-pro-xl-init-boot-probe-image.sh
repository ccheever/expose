#!/bin/bash
# Expose OS - Pixel 10 Pro XL footer-aware init_boot wrapper probe builder
# @ref LLP 0105#phase-1-boot-chain-and-observability — early-userspace work should stay narrowly scoped and evidence-driven
# @ref LLP 0108#footer-aware-bootimg--phase-0-initramfs-probe — boot.img cmdline control is proven, but custom boot.img ramdisks still lack execution evidence, so init_boot is the likely next control point

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
FACTORY_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images"
DEFAULT_STAGED_BUNDLE_DIR="$(
    ls -dt "$FACTORY_ROOT"/mustang-* 2>/dev/null | head -1 || true
)"
STAGED_BUNDLE_DIR="${STAGED_BUNDLE_DIR:-$DEFAULT_STAGED_BUNDLE_DIR}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$STAGED_BUNDLE_DIR/unpacked/image/init_boot.img}"
WORK_DIR="${WORK_DIR:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-init-boot-probe-work}"
UNPACK_DIR="$WORK_DIR/unpack"
ROOT_DIR="$WORK_DIR/root"
MERGED_CPIO="$WORK_DIR/merged.cpio"
MERGED_RAMDISK="$WORK_DIR/merged-ramdisk.lz4"
OUTPUT_IMAGE="${OUTPUT_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-init-boot-probe.img}"
AVB_INFO_FILE="$WORK_DIR/stock-init-boot-avb-info.txt"
VERIFY_INFO_FILE="$WORK_DIR/verify-info.txt"
AVBTOOL_PY="${AVBTOOL_PY:-}"
BUSYBOX_BIN="${BUSYBOX_BIN:-$EXPOSE_BUILD_ROOT/busybox/busybox}"
STOCK_INIT_BACKUP_NAME="${STOCK_INIT_BACKUP_NAME:-init.expose-stock}"
PROBE_TAG="${PROBE_TAG:-pixel10xl_init_boot_wrapper_$(date -u +%Y%m%dT%H%M%SZ)}"
WRAPPER_MODE="${WRAPPER_MODE:-minimal}"
DEFERRED_KMSG_DELAY_SECONDS="${DEFERRED_KMSG_DELAY_SECONDS:-20}"
DEFERRED_DATA_MARKER_MAX_ATTEMPTS="${DEFERRED_DATA_MARKER_MAX_ATTEMPTS:-60}"
DEFERRED_DATA_MARKER_INTERVAL_SECONDS="${DEFERRED_DATA_MARKER_INTERVAL_SECONDS:-1}"
RAMDISK_PROP_KEY="${RAMDISK_PROP_KEY:-ro.bootimage.build.uuid}"
RAMDISK_PROP_VALUE="${RAMDISK_PROP_VALUE:-$PROBE_TAG}"
RAMDISK_PROP_COMMENT="${RAMDISK_PROP_COMMENT:-# expose-probe-comment $PROBE_TAG}"
METADATA_MARKER_PATH="${METADATA_MARKER_PATH:-/metadata/expose/init-boot-wrapper-ran.txt}"
DATA_MARKER_PATH="${DATA_MARKER_PATH:-/data/local/tmp/expose-init-boot-wrapper-ran.txt}"
FAKEROOT_STATE_FILE="$WORK_DIR/fakeroot.state"

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

require_file() {
    if [ ! -f "$1" ]; then
        echo "ERROR: Required file not found: $1" >&2
        exit 1
    fi
}

parse_avb_value() {
    local key="$1"
    local file="$2"

    awk -F': *' -v key="$key" '$1 == key { print $2; exit }' "$file"
}

parse_avb_prop() {
    local key="$1"
    local file="$2"

    sed -n "s/^    Prop: $key -> '\\(.*\\)'$/\\1/p" "$file" | head -1
}

set_mkbootimg_arg() {
    local key="$1"
    local value="$2"
    local -a updated=()
    local found=0
    local skip_next=0

    for ((i = 0; i < ${#MKBOOTIMG_ARGS[@]}; i++)); do
        if [ "$skip_next" -eq 1 ]; then
            skip_next=0
            continue
        fi

        if [ "${MKBOOTIMG_ARGS[$i]}" = "$key" ]; then
            updated+=("$key" "$value")
            found=1
            skip_next=1
            continue
        fi

        updated+=("${MKBOOTIMG_ARGS[$i]}")
    done

    if [ "$found" -eq 0 ]; then
        updated+=("$key" "$value")
    fi

    MKBOOTIMG_ARGS=("${updated[@]}")
}

ensure_avbtool() {
    if [ -n "$AVBTOOL_PY" ]; then
        require_file "$AVBTOOL_PY"
        AVBTOOL=(python3 "$AVBTOOL_PY")
        return
    fi

    if command -v avbtool >/dev/null 2>&1; then
        AVBTOOL=(avbtool)
        return
    fi

    cat >&2 <<'EOF'
ERROR: avbtool is required for footer-aware Pixel init_boot repacking.
Install avbtool or point AVBTOOL_PY at an official AOSP avbtool.py.
EOF
    exit 1
}

ensure_fakeroot() {
    if command -v fakeroot >/dev/null 2>&1; then
        FAKEROOT=(fakeroot -s "$FAKEROOT_STATE_FILE")
        return
    fi

    cat >&2 <<'EOF'
ERROR: fakeroot is required for Pixel init_boot wrapper repacking so stock device nodes
such as /dev/console and /dev/kmsg survive the rebuilt ramdisk.
EOF
    exit 1
}

require_command unpack_bootimg
require_command mkbootimg
require_command python3
require_command cpio
require_command lz4
ensure_avbtool
ensure_fakeroot

if [ ! -x "$BUSYBOX_BIN" ]; then
    "$SCRIPT_DIR/build-phase0-initramfs.sh"
fi

if [ -z "$STAGED_BUNDLE_DIR" ] || [ ! -d "$STAGED_BUNDLE_DIR" ]; then
    echo "ERROR: Could not determine a staged Pixel factory-image directory." >&2
    echo "Set STAGED_BUNDLE_DIR explicitly or stage a Pixel factory image first." >&2
    exit 1
fi

require_file "$STOCK_INIT_BOOT_IMAGE"
require_file "$BUSYBOX_BIN"

rm -rf "$WORK_DIR"
mkdir -p "$UNPACK_DIR" "$ROOT_DIR"

echo "Unpacking stock init_boot image:"
echo "  source: $STOCK_INIT_BOOT_IMAGE"
unpack_bootimg --boot_img "$STOCK_INIT_BOOT_IMAGE" --out "$UNPACK_DIR" --format=mkbootimg -0 >"$WORK_DIR/mkbootimg.args"

declare -a MKBOOTIMG_ARGS=()
while IFS= read -r -d '' arg; do
    MKBOOTIMG_ARGS+=("$arg")
done <"$WORK_DIR/mkbootimg.args"

STOCK_RAMDISK_IMAGE="$UNPACK_DIR/ramdisk"
require_file "$STOCK_RAMDISK_IMAGE"

WRAPPER_TEMPLATE="$WORK_DIR/init.wrapper"
RC_MARKER_TEMPLATE="$WORK_DIR/expose-initboot-marker.rc"
RAMDISK_PROP_TEMPLATE="$WORK_DIR/ramdisk-build.prop"
case "$WRAPPER_MODE" in
    minimal)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
if [ -w /dev/kmsg ]; then
    echo "<6>EXPOSE-INITBOOT: minimal wrapper entered probe=$PROBE_TAG" >/dev/kmsg
fi
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh)
        ;;
    deferred-kmsg)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
(
    sleep $DEFERRED_KMSG_DELAY_SECONDS
    if [ -w /dev/kmsg ]; then
        echo "<6>EXPOSE-INITBOOT: deferred wrapper marker probe=$PROBE_TAG delay=$DEFERRED_KMSG_DELAY_SECONDS" >/dev/kmsg
    fi
) &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh sleep)
        ;;
    deferred-data-marker)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
DATA_MARKER_PATH='$DATA_MARKER_PATH'
DATA_MARKER_DIR="\${DATA_MARKER_PATH%/*}"
PROBE_TAG='$PROBE_TAG'

(
    attempts=0
    while [ "\$attempts" -lt "$DEFERRED_DATA_MARKER_MAX_ATTEMPTS" ]; do
        if [ -d "\$DATA_MARKER_DIR" ]; then
            echo "\$PROBE_TAG" >"\$DATA_MARKER_PATH" 2>/dev/null || true
            break
        fi
        attempts=\$((attempts + 1))
        sleep "$DEFERRED_DATA_MARKER_INTERVAL_SECONDS"
    done
) &
exec "/$STOCK_INIT_BACKUP_NAME" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh sleep)
        ;;
    rc-write-data-marker)
        cat >"$RC_MARKER_TEMPLATE" <<EOF
on property:sys.boot_completed=1
    write $DATA_MARKER_PATH $PROBE_TAG
EOF
        BUSYBOX_COMMANDS=()
        ;;
    ramdisk-build-prop)
        cat >"$RAMDISK_PROP_TEMPLATE" <<EOF
$RAMDISK_PROP_KEY=$RAMDISK_PROP_VALUE
EOF
        BUSYBOX_COMMANDS=()
        ;;
    ramdisk-build-prop-comment)
        cat >"$RAMDISK_PROP_TEMPLATE" <<EOF
$RAMDISK_PROP_COMMENT
EOF
        BUSYBOX_COMMANDS=()
        ;;
    aggressive)
        cat >"$WRAPPER_TEMPLATE" <<EOF
#!/bin/sh
PATH=/bin

PROBE_TAG='$PROBE_TAG'
STOCK_INIT='/$STOCK_INIT_BACKUP_NAME'
METADATA_MARKER_PATH='$METADATA_MARKER_PATH'
DATA_MARKER_PATH='$DATA_MARKER_PATH'

log() {
    if [ -w /dev/kmsg ]; then
        echo "<6>EXPOSE-INITBOOT: \$*" >/dev/kmsg
    fi
}

mount -t proc proc /proc 2>/dev/null || true
mount -t sysfs sysfs /sys 2>/dev/null || true
mount -t devtmpfs devtmpfs /dev 2>/dev/null || true

log "wrapper entered probe=\$PROBE_TAG"

if [ -r /proc/cmdline ]; then
    log "cmdline=\$(cat /proc/cmdline)"
fi

if [ -x "\$STOCK_INIT" ]; then
    log "handoff target present path=\$STOCK_INIT"
else
    log "handoff target missing path=\$STOCK_INIT"
fi

(
    sleep 1
    log "background marker after 1s probe=\$PROBE_TAG"
    sleep 4
    log "background marker after 5s probe=\$PROBE_TAG"

    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        if grep -q ' /metadata ' /proc/mounts 2>/dev/null; then
            mkdir -p "\$(dirname "\$METADATA_MARKER_PATH")" 2>/dev/null || true
            echo "\$PROBE_TAG" >"\$METADATA_MARKER_PATH" 2>/dev/null || true
            log "metadata marker attempted path=\$METADATA_MARKER_PATH"
            break
        fi
        sleep 1
    done

    for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
        if grep -q ' /data ' /proc/mounts 2>/dev/null; then
            mkdir -p "\$(dirname "\$DATA_MARKER_PATH")" 2>/dev/null || true
            echo "\$PROBE_TAG" >"\$DATA_MARKER_PATH" 2>/dev/null || true
            log "data marker attempted path=\$DATA_MARKER_PATH"
            break
        fi
        sleep 1
    done
) &

exec "\$STOCK_INIT" "\$@"
EOF
        BUSYBOX_COMMANDS=(sh mount cat sleep mkdir ls touch grep echo uname head dirname)
        ;;
    *)
        echo "ERROR: Unsupported WRAPPER_MODE: $WRAPPER_MODE" >&2
        echo "Use WRAPPER_MODE=minimal, WRAPPER_MODE=deferred-kmsg, WRAPPER_MODE=deferred-data-marker, WRAPPER_MODE=rc-write-data-marker, WRAPPER_MODE=ramdisk-build-prop, WRAPPER_MODE=ramdisk-build-prop-comment, or WRAPPER_MODE=aggressive." >&2
        exit 1
        ;;
esac
BUSYBOX_COMMANDS_STR="${BUSYBOX_COMMANDS[*]}"

FAKEROOT_SCRIPT="$WORK_DIR/fakeroot-repack.sh"
cat >"$FAKEROOT_SCRIPT" <<EOF
#!/bin/bash
set -euo pipefail
cd "$ROOT_DIR"
set +e
lz4 -dc "$STOCK_RAMDISK_IMAGE" | cpio -idmu --quiet
status=\$?
set -e
if [ "\$status" -ne 0 ] && [ "\$status" -ne 2 ]; then
    echo "ERROR: failed to extract stock init_boot ramdisk (cpio exit \$status)" >&2
    exit "\$status"
fi

if [ ! -x init ]; then
    echo "ERROR: Stock init_boot ramdisk did not contain an executable /init" >&2
    exit 1
fi

if [ "$WRAPPER_MODE" = "rc-write-data-marker" ]; then
    mkdir -p system/etc/init
    install -m 0644 "$RC_MARKER_TEMPLATE" system/etc/init/expose-initboot-marker.rc
elif [ "$WRAPPER_MODE" = "ramdisk-build-prop" ]; then
    mkdir -p system/etc/ramdisk
    if [ -f system/etc/ramdisk/build.prop ]; then
        awk -F= -v OFS='=' -v key="$RAMDISK_PROP_KEY" -v value="$RAMDISK_PROP_VALUE" '
            \$1 == key {
                print key, value
                seen=1
                next
            }
            { print }
            END {
                if (!seen) {
                    print key, value
                }
            }
        ' system/etc/ramdisk/build.prop >system/etc/ramdisk/build.prop.expose-tmp
        chmod --reference=system/etc/ramdisk/build.prop system/etc/ramdisk/build.prop.expose-tmp
        mv system/etc/ramdisk/build.prop.expose-tmp system/etc/ramdisk/build.prop
    else
        cat "$RAMDISK_PROP_TEMPLATE" >system/etc/ramdisk/build.prop
    fi
elif [ "$WRAPPER_MODE" = "ramdisk-build-prop-comment" ]; then
    mkdir -p system/etc/ramdisk
    if [ -f system/etc/ramdisk/build.prop ]; then
        cat "$RAMDISK_PROP_TEMPLATE" >>system/etc/ramdisk/build.prop
    else
        cat "$RAMDISK_PROP_TEMPLATE" >system/etc/ramdisk/build.prop
    fi
else
    mv init "$STOCK_INIT_BACKUP_NAME"
    mkdir -p bin
    install -m 0755 "$BUSYBOX_BIN" bin/busybox
    for cmd in $BUSYBOX_COMMANDS_STR; do
        ln -sf busybox "bin/\$cmd"
    done

    install -m 0755 "$WRAPPER_TEMPLATE" init
fi
find . -print0 | cpio --null -o --format=newc >"$MERGED_CPIO"
EOF
chmod 0755 "$FAKEROOT_SCRIPT"

"${FAKEROOT[@]}" bash "$FAKEROOT_SCRIPT"

lz4 -l -z -f "$MERGED_CPIO" "$MERGED_RAMDISK" >/dev/null

set_mkbootimg_arg --ramdisk "$MERGED_RAMDISK"
set_mkbootimg_arg --output "$OUTPUT_IMAGE"

"${AVBTOOL[@]}" info_image --image "$STOCK_INIT_BOOT_IMAGE" >"$AVB_INFO_FILE"

PARTITION_SIZE="$(parse_avb_value "Image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ROLLBACK_INDEX="$(parse_avb_value "Rollback Index" "$AVB_INFO_FILE" | awk '{ print $1 }')"
SALT="$(sed -n 's/^      Salt: *//p' "$AVB_INFO_FILE" | head -1)"
PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$AVB_INFO_FILE" | head -1)"
INIT_BOOT_OS_VERSION="$(parse_avb_prop "com.android.build.init_boot.os_version" "$AVB_INFO_FILE")"
INIT_BOOT_FINGERPRINT="$(parse_avb_prop "com.android.build.init_boot.fingerprint" "$AVB_INFO_FILE")"
INIT_BOOT_SECURITY_PATCH="$(parse_avb_prop "com.android.build.init_boot.security_patch" "$AVB_INFO_FILE")"

if [ -z "$PARTITION_SIZE" ] || [ -z "$ROLLBACK_INDEX" ] || [ -z "$SALT" ] || [ -z "$PARTITION_NAME" ]; then
    echo "ERROR: Could not parse required AVB footer metadata from $STOCK_INIT_BOOT_IMAGE" >&2
    exit 1
fi

mkdir -p "$(dirname "$OUTPUT_IMAGE")"

echo "Building Pixel init_boot probe image:"
echo "  output:         $OUTPUT_IMAGE"
echo "  probe tag:      $PROBE_TAG"
echo "  wrapper mode:   $WRAPPER_MODE"
if [ "$WRAPPER_MODE" = "deferred-kmsg" ]; then
    echo "  deferred delay: $DEFERRED_KMSG_DELAY_SECONDS"
elif [ "$WRAPPER_MODE" = "deferred-data-marker" ]; then
    echo "  data attempts:  $DEFERRED_DATA_MARKER_MAX_ATTEMPTS"
    echo "  data interval:  $DEFERRED_DATA_MARKER_INTERVAL_SECONDS"
    echo "  data marker:    $DATA_MARKER_PATH"
elif [ "$WRAPPER_MODE" = "rc-write-data-marker" ]; then
    echo "  data marker:    $DATA_MARKER_PATH"
elif [ "$WRAPPER_MODE" = "ramdisk-build-prop" ]; then
    echo "  ramdisk prop:   $RAMDISK_PROP_KEY"
    echo "  prop value:     $RAMDISK_PROP_VALUE"
elif [ "$WRAPPER_MODE" = "ramdisk-build-prop-comment" ]; then
    echo "  prop comment:   $RAMDISK_PROP_COMMENT"
fi
echo "  partition size: $PARTITION_SIZE"
mkbootimg "${MKBOOTIMG_ARGS[@]}"

unpack_bootimg --boot_img "$OUTPUT_IMAGE" --out "$WORK_DIR/verify" >"$VERIFY_INFO_FILE"

"${AVBTOOL[@]}" add_hash_footer \
    --image "$OUTPUT_IMAGE" \
    --partition_name "$PARTITION_NAME" \
    --partition_size "$PARTITION_SIZE" \
    --algorithm NONE \
    --rollback_index "$ROLLBACK_INDEX" \
    --salt "$SALT" \
    --prop "com.android.build.init_boot.os_version:$INIT_BOOT_OS_VERSION" \
    --prop "com.android.build.init_boot.fingerprint:$INIT_BOOT_FINGERPRINT" \
    --prop "com.android.build.init_boot.security_patch:$INIT_BOOT_SECURITY_PATCH"

sha256sum "$OUTPUT_IMAGE"

cat <<EOF
Created Pixel init_boot probe image: $OUTPUT_IMAGE
Wrapper mode: $WRAPPER_MODE
$(if [ "$WRAPPER_MODE" = "deferred-kmsg" ]; then printf 'Deferred delay: %s seconds\n' "$DEFERRED_KMSG_DELAY_SECONDS"; fi)
$(if [ "$WRAPPER_MODE" = "deferred-data-marker" ]; then printf 'Data marker path: %s\nData attempts: %s\nData interval: %s seconds\n' "$DATA_MARKER_PATH" "$DEFERRED_DATA_MARKER_MAX_ATTEMPTS" "$DEFERRED_DATA_MARKER_INTERVAL_SECONDS"; fi)
$(if [ "$WRAPPER_MODE" = "rc-write-data-marker" ]; then printf 'Data marker path: %s\n' "$DATA_MARKER_PATH"; fi)
$(if [ "$WRAPPER_MODE" = "ramdisk-build-prop" ]; then printf 'Ramdisk property: %s=%s\n' "$RAMDISK_PROP_KEY" "$RAMDISK_PROP_VALUE"; fi)
$(if [ "$WRAPPER_MODE" = "ramdisk-build-prop-comment" ]; then printf 'Ramdisk comment: %s\n' "$RAMDISK_PROP_COMMENT"; fi)

Suggested next steps:
  ./scripts/fastboot-flash-active-init-boot.sh $OUTPUT_IMAGE
  Use a footer-aware boot.img cmdline probe or stock boot.img to observe whether the wrapper ran.
  Restore the staged stock init_boot image afterward with:
    ./scripts/fastboot-flash-active-init-boot.sh $STOCK_INIT_BOOT_IMAGE
EOF
