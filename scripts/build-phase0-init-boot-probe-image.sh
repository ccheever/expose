#!/bin/bash
# Expose OS Phase 0 — build a temporary Nothing init_boot probe image
# @ref LLP 0066#why-android-boot-images-for-boot-init_boot-vendor_boot — modern Android devices split boot metadata across boot, init_boot, and vendor_boot
# @ref LLP 0114#m6-early-userspace-init_boot-gate — after the property-only
# init_boot breadcrumb passed, the minimal wrapper mode pairs a build.prop
# control with immediate stock /init handoff. The short-delay, uname-observe,
# private-mount, private-dev-tmpfs-isolation, private substrate, substrate
# observe, native substrate, and native stage0 supervisor modes isolate bounded
# PID 1 work, while the pre-Android scout mode is deliberately guarded because
# its first run caused a bootloader/logo loop.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
IMAGES_DIR="$EXPOSE_BUILD_ROOT/images"
ARCHIVE_ROOT="${ARCHIVE_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$ARCHIVE_ROOT/image-boot/init_boot.img}"
STOCK_RAMDISK_IMAGE="${STOCK_RAMDISK_IMAGE:-$ARCHIVE_ROOT/unpacked/init_boot/ramdisk}"
BUSYBOX_BIN="${BUSYBOX_BIN:-$EXPOSE_BUILD_ROOT/busybox/busybox}"
WORK_DIR="${WORK_DIR:-$EXPOSE_BUILD_ROOT/rootfs/init_boot_probe}"
NATIVE_HELPER_CC="${NATIVE_HELPER_CC:-aarch64-linux-gnu-gcc}"
NATIVE_STAGE0_DWELL_SECONDS="${NATIVE_STAGE0_DWELL_SECONDS:-30}"
NATIVE_STAGE0_CHILD_SECONDS="${NATIVE_STAGE0_CHILD_SECONDS:-3}"
NATIVE_STAGE0_HEARTBEAT_SECONDS="${NATIVE_STAGE0_HEARTBEAT_SECONDS:-5}"
PREVIEW_ROOT_DIR="$WORK_DIR/preview-root"
ROOT_DIR="$WORK_DIR/root"
UNPACK_DIR="$WORK_DIR/unpack"
NATIVE_SUBSTRATE_HELPER_SOURCE="$WORK_DIR/expose-substrate-native-helper.c"
NATIVE_SUBSTRATE_HELPER_BINARY="$WORK_DIR/expose-substrate-native-helper"
NATIVE_STAGE0_SUPERVISOR_SOURCE="$WORK_DIR/expose-stage0-supervisor.c"
NATIVE_STAGE0_SUPERVISOR_BINARY="$WORK_DIR/expose-stage0-supervisor"
MERGED_CPIO="$WORK_DIR/merged.cpio"
MERGED_RAMDISK="$WORK_DIR/merged-ramdisk.lz4"
FAKEROOT_STATE_FILE="$WORK_DIR/fakeroot.state"
FAKEROOT_SCRIPT="$WORK_DIR/fakeroot-repack.sh"
OUTPUT_IMAGE="${OUTPUT_IMAGE:-$IMAGES_DIR/init_boot-expose-probe.img}"
AVBTOOL_PY="${AVBTOOL_PY:-$EXPOSE_BUILD_ROOT/tools/avbtool.py}"
AVB_INFO_FILE="$WORK_DIR/stock-avb-info.txt"
VERIFY_INFO_FILE="$WORK_DIR/verify-info.txt"
OUTPUT_AVB_INFO_FILE="$WORK_DIR/output-avb-info.txt"
SUMMARY_FILE_DEFAULT="${OUTPUT_IMAGE%.img}.summary.txt"
if [ "$SUMMARY_FILE_DEFAULT" = "$OUTPUT_IMAGE" ]; then
    SUMMARY_FILE_DEFAULT="${OUTPUT_IMAGE}.summary.txt"
fi
SUMMARY_FILE="${SUMMARY_FILE:-$SUMMARY_FILE_DEFAULT}"
HEADER_VERSION="${HEADER_VERSION:-4}"
STOCK_INIT_BACKUP_NAME="${STOCK_INIT_BACKUP_NAME:-init.expose-stock}"
PROBE_MODE="${PROBE_MODE:-init-wrapper}"
PROBE_TAG="${PROBE_TAG:-nothing_init_boot_probe_$(date -u +%Y%m%dT%H%M%SZ)}"
RAMDISK_PROP_KEY="${RAMDISK_PROP_KEY:-ro.bootimage.build.id}"
RAMDISK_PROP_VALUE="${RAMDISK_PROP_VALUE:-AQ3A.250924.909}"
WRAPPER_DELAY_SECONDS="${WRAPPER_DELAY_SECONDS:-5}"
SCOUT_DELAY_SECONDS="${SCOUT_DELAY_SECONDS:-60}"
ALLOW_PREANDROID_SCOUT_RISK="${ALLOW_PREANDROID_SCOUT_RISK:-no}"
CPIO_PATCHER="${CPIO_PATCHER:-$SCRIPT_DIR/patch-cpio-newc.py}"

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

sha256_file() {
    sha256sum "$1" | awk '{print $1}'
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

read_prop_value() {
    local path="$1"
    local key="$2"

    awk -F= -v key="$key" '
        $1 == key {
            sub(/^[^=]*=/, "", $0)
            print
            exit
        }
    ' "$path"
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
    if command -v avbtool >/dev/null 2>&1; then
        AVBTOOL=(avbtool)
        AVBTOOL_SOURCE="command:avbtool"
        return
    fi

    require_file "$AVBTOOL_PY"
    AVBTOOL=(python3 "$AVBTOOL_PY")
    AVBTOOL_SOURCE="$AVBTOOL_PY"
}

build_native_substrate_helper() {
    local source="$1"
    local output="$2"

    require_command "$NATIVE_HELPER_CC"

    cat >"$source" <<'EOS'
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/utsname.h>
#include <unistd.h>

#ifndef PROBE_TAG
#define PROBE_TAG "unknown"
#endif

static void log_marker(const char *fmt, ...) {
    char body[768];
    char line[896];
    va_list ap;
    int fd;
    int body_len;
    int line_len;
    ssize_t written;

    va_start(ap, fmt);
    body_len = vsnprintf(body, sizeof(body), fmt, ap);
    va_end(ap);
    if (body_len < 0) {
        return;
    }

    line_len = snprintf(
        line,
        sizeof(line),
        "<6>EXPOSE-SUBSTRATE-NATIVE: tag=%s %s\n",
        PROBE_TAG,
        body);
    if (line_len <= 0) {
        return;
    }
    if ((size_t)line_len >= sizeof(line)) {
        line_len = (int)sizeof(line) - 1;
        line[line_len] = '\n';
    }

    fd = open("/expose-devtmp/kmsg", O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
    }
    if (fd >= 0) {
        written = write(fd, line, (size_t)line_len);
        (void)written;
        close(fd);
    }
}

static void log_file_lines(const char *label, const char *path, int max_lines) {
    char buf[4096];
    ssize_t n;
    int fd;
    int lines = 0;
    char *cursor;
    char *start;

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        log_marker("%s=unreadable path=%s errno=%d", label, path, errno);
        return;
    }

    n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n < 0) {
        log_marker("%s=read-failed path=%s errno=%d", label, path, errno);
        return;
    }
    buf[n] = '\0';

    start = buf;
    for (cursor = buf; *cursor != '\0' && lines < max_lines; cursor++) {
        if (*cursor == '\n') {
            *cursor = '\0';
            log_marker("%s=%s", label, start);
            start = cursor + 1;
            lines++;
        }
    }
    if (*start != '\0' && lines < max_lines) {
        log_marker("%s=%s", label, start);
    }
}

static void log_devnode(const char *name) {
    char path[128];
    struct stat st;

    snprintf(path, sizeof(path), "/expose-devtmp/%s", name);
    if (lstat(path, &st) != 0) {
        log_marker("devnode name=%s result=missing errno=%d", name, errno);
        return;
    }

    if (!S_ISCHR(st.st_mode)) {
        log_marker("devnode name=%s result=present type=not-char mode=%o", name, st.st_mode & 07777);
        return;
    }

    log_marker(
        "devnode name=%s result=present type=char major=%u minor=%u mode=%o",
        name,
        major(st.st_rdev),
        minor(st.st_rdev),
        st.st_mode & 07777);
}

int main(void) {
    struct utsname uts;

    log_marker("event=entered pid=%ld ppid=%ld native=1", (long)getpid(), (long)getppid());

    if (uname(&uts) == 0) {
        log_marker(
            "uname=sysname:%s release:%s version:%s machine:%s",
            uts.sysname,
            uts.release,
            uts.version,
            uts.machine);
    } else {
        log_marker("uname=failed errno=%d", errno);
    }

    log_file_lines("self_status", "/expose-proc/self/status", 12);
    log_file_lines("mounts", "/expose-proc/mounts", 12);

    log_devnode("null");
    log_devnode("zero");
    log_devnode("random");
    log_devnode("urandom");
    log_devnode("kmsg");

    log_marker("event=exiting status=0");
    return 0;
}
EOS

    "$NATIVE_HELPER_CC" \
        -static \
        -Os \
        -s \
        -DPROBE_TAG="\"$PROBE_TAG\"" \
        -o "$output" \
        "$source"
}

build_native_stage0_supervisor() {
    local source="$1"
    local output="$2"

    require_command "$NATIVE_HELPER_CC"

    cat >"$source" <<'EOS'
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <sys/types.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <unistd.h>

#ifndef PROBE_TAG
#define PROBE_TAG "unknown"
#endif

#ifndef NATIVE_STAGE0_DWELL_SECONDS
#define NATIVE_STAGE0_DWELL_SECONDS 30
#endif

#ifndef NATIVE_STAGE0_CHILD_SECONDS
#define NATIVE_STAGE0_CHILD_SECONDS 3
#endif

#ifndef NATIVE_STAGE0_HEARTBEAT_SECONDS
#define NATIVE_STAGE0_HEARTBEAT_SECONDS 5
#endif

static void log_marker(const char *fmt, ...) {
    char body[768];
    char line[896];
    va_list ap;
    int fd;
    int body_len;
    int line_len;
    ssize_t written;

    va_start(ap, fmt);
    body_len = vsnprintf(body, sizeof(body), fmt, ap);
    va_end(ap);
    if (body_len < 0) {
        return;
    }

    line_len = snprintf(
        line,
        sizeof(line),
        "<6>EXPOSE-STAGE0-SUPERVISOR: tag=%s %s\n",
        PROBE_TAG,
        body);
    if (line_len <= 0) {
        return;
    }
    if ((size_t)line_len >= sizeof(line)) {
        line_len = (int)sizeof(line) - 1;
        line[line_len] = '\n';
    }

    fd = open("/expose-devtmp/kmsg", O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        fd = open("/dev/kmsg", O_WRONLY | O_CLOEXEC);
    }
    if (fd >= 0) {
        written = write(fd, line, (size_t)line_len);
        (void)written;
        close(fd);
    }
}

static void log_file_lines(const char *label, const char *path, int max_lines) {
    char buf[4096];
    ssize_t n;
    int fd;
    int lines = 0;
    char *cursor;
    char *start;

    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        log_marker("%s=unreadable path=%s errno=%d", label, path, errno);
        return;
    }

    n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n < 0) {
        log_marker("%s=read-failed path=%s errno=%d", label, path, errno);
        return;
    }
    buf[n] = '\0';

    start = buf;
    for (cursor = buf; *cursor != '\0' && lines < max_lines; cursor++) {
        if (*cursor == '\n') {
            *cursor = '\0';
            log_marker("%s=%s", label, start);
            start = cursor + 1;
            lines++;
        }
    }
    if (*start != '\0' && lines < max_lines) {
        log_marker("%s=%s", label, start);
    }
}

static void log_devnode(const char *name) {
    char path[128];
    struct stat st;

    snprintf(path, sizeof(path), "/expose-devtmp/%s", name);
    if (lstat(path, &st) != 0) {
        log_marker("devnode name=%s result=missing errno=%d", name, errno);
        return;
    }

    if (!S_ISCHR(st.st_mode)) {
        log_marker("devnode name=%s result=present type=not-char mode=%o", name, st.st_mode & 07777);
        return;
    }

    log_marker(
        "devnode name=%s result=present type=char major=%u minor=%u mode=%o",
        name,
        major(st.st_rdev),
        minor(st.st_rdev),
        st.st_mode & 07777);
}

static void log_mount_and_nodes(void) {
    log_file_lines("self_status", "/expose-proc/self/status", 10);
    log_file_lines("mounts", "/expose-proc/mounts", 12);
    log_devnode("null");
    log_devnode("zero");
    log_devnode("random");
    log_devnode("urandom");
    log_devnode("kmsg");
}

static void run_child(void) {
    log_marker(
        "role=child event=entered pid=%ld ppid=%ld sleep_seconds=%d",
        (long)getpid(),
        (long)getppid(),
        NATIVE_STAGE0_CHILD_SECONDS);
    sleep(NATIVE_STAGE0_CHILD_SECONDS);
    log_marker("role=child event=exiting status=0");
    _exit(0);
}

int main(void) {
    struct utsname uts;
    pid_t child;
    pid_t waited;
    int status = 0;
    int elapsed = 0;

    log_marker(
        "role=supervisor event=entered pid=%ld ppid=%ld native=1 dwell_seconds=%d",
        (long)getpid(),
        (long)getppid(),
        NATIVE_STAGE0_DWELL_SECONDS);

    if (uname(&uts) == 0) {
        log_marker(
            "role=supervisor uname=sysname:%s release:%s version:%s machine:%s",
            uts.sysname,
            uts.release,
            uts.version,
            uts.machine);
    } else {
        log_marker("role=supervisor uname=failed errno=%d", errno);
    }

    log_mount_and_nodes();

    child = fork();
    if (child < 0) {
        log_marker("role=supervisor child event=fork-failed errno=%d", errno);
        return 21;
    }

    if (child == 0) {
        run_child();
    }

    log_marker("role=supervisor child event=started pid=%ld", (long)child);
    waited = waitpid(child, &status, 0);
    if (waited == child) {
        if (WIFEXITED(status)) {
            log_marker("role=supervisor child event=reaped pid=%ld exit_status=%d", (long)child, WEXITSTATUS(status));
        } else if (WIFSIGNALED(status)) {
            log_marker("role=supervisor child event=reaped pid=%ld signal=%d", (long)child, WTERMSIG(status));
        } else {
            log_marker("role=supervisor child event=reaped pid=%ld status=%d", (long)child, status);
        }
    } else {
        log_marker("role=supervisor child event=wait-failed pid=%ld errno=%d", (long)child, errno);
        return 22;
    }

    while (elapsed < NATIVE_STAGE0_DWELL_SECONDS) {
        int remaining = NATIVE_STAGE0_DWELL_SECONDS - elapsed;
        int step = remaining < NATIVE_STAGE0_HEARTBEAT_SECONDS ? remaining : NATIVE_STAGE0_HEARTBEAT_SECONDS;

        log_marker("role=supervisor event=heartbeat elapsed_seconds=%d remaining_seconds=%d", elapsed, remaining);
        sleep(step);
        elapsed += step;
    }

    log_marker("role=supervisor event=exiting status=0 elapsed_seconds=%d", elapsed);
    return 0;
}
EOS

    "$NATIVE_HELPER_CC" \
        -static \
        -Os \
        -s \
        -DPROBE_TAG="\"$PROBE_TAG\"" \
        -DNATIVE_STAGE0_DWELL_SECONDS="$NATIVE_STAGE0_DWELL_SECONDS" \
        -DNATIVE_STAGE0_CHILD_SECONDS="$NATIVE_STAGE0_CHILD_SECONDS" \
        -DNATIVE_STAGE0_HEARTBEAT_SECONDS="$NATIVE_STAGE0_HEARTBEAT_SECONDS" \
        -o "$output" \
        "$source"
}

require_command cpio
require_command lz4
require_command sha256sum
require_command awk
require_command chmod
require_command find
require_command mkbootimg
require_command python3
require_command stat
require_command unpack_bootimg

require_file "$STOCK_INIT_BOOT_IMAGE"
require_file "$STOCK_RAMDISK_IMAGE"
ensure_avbtool

if [ "$PROBE_MODE" = "init-wrapper-preandroid-scout-with-build-prop" ] &&
    [ "$ALLOW_PREANDROID_SCOUT_RISK" != "yes" ]; then
    echo "ERROR: init-wrapper-preandroid-scout-with-build-prop previously caused a bootloader/logo loop on FroggerPro." >&2
    echo "Set ALLOW_PREANDROID_SCOUT_RISK=yes only when deliberately reproducing that high-risk path." >&2
    exit 1
fi

case "$PROBE_MODE" in
    init-wrapper|init-wrapper-minimal-with-build-prop|init-wrapper-short-delay-with-build-prop|init-wrapper-uname-observe-with-build-prop|init-wrapper-private-mount-inventory-with-build-prop|init-wrapper-private-dev-tmpfs-isolation-with-build-prop|init-wrapper-private-proc-dev-tmpfs-substrate-with-build-prop|init-wrapper-private-proc-dev-tmpfs-substrate-observe-with-build-prop|init-wrapper-private-proc-dev-tmpfs-native-substrate-with-build-prop|init-wrapper-private-proc-dev-tmpfs-native-stage0-supervisor-with-build-prop|init-wrapper-preandroid-scout-with-build-prop)
        NEED_BUSYBOX="yes"
        ;;
    *)
        NEED_BUSYBOX="no"
        ;;
esac

if [ "$NEED_BUSYBOX" = "yes" ] && [ ! -x "$BUSYBOX_BIN" ]; then
    "$SCRIPT_DIR/build-phase0-initramfs.sh"
fi

if [ "$NEED_BUSYBOX" = "yes" ] && [ ! -x "$BUSYBOX_BIN" ]; then
    echo "ERROR: BusyBox binary not found: $BUSYBOX_BIN" >&2
    exit 1
fi

mkdir -p "$IMAGES_DIR" "$WORK_DIR"
rm -rf "$PREVIEW_ROOT_DIR" "$ROOT_DIR" "$UNPACK_DIR"
rm -f "$MERGED_CPIO" "$MERGED_RAMDISK" "$FAKEROOT_STATE_FILE" "$FAKEROOT_SCRIPT"
mkdir -p "$PREVIEW_ROOT_DIR" "$ROOT_DIR"

NATIVE_SUBSTRATE_HELPER_SHA256=""
NATIVE_STAGE0_SUPERVISOR_SHA256=""
if [ "$PROBE_MODE" = "init-wrapper-private-proc-dev-tmpfs-native-substrate-with-build-prop" ]; then
    build_native_substrate_helper "$NATIVE_SUBSTRATE_HELPER_SOURCE" "$NATIVE_SUBSTRATE_HELPER_BINARY"
    NATIVE_SUBSTRATE_HELPER_SHA256="$(sha256_file "$NATIVE_SUBSTRATE_HELPER_BINARY")"
elif [ "$PROBE_MODE" = "init-wrapper-private-proc-dev-tmpfs-native-stage0-supervisor-with-build-prop" ]; then
    build_native_stage0_supervisor "$NATIVE_STAGE0_SUPERVISOR_SOURCE" "$NATIVE_STAGE0_SUPERVISOR_BINARY"
    NATIVE_STAGE0_SUPERVISOR_SHA256="$(sha256_file "$NATIVE_STAGE0_SUPERVISOR_BINARY")"
fi

(
    cd "$PREVIEW_ROOT_DIR"
    set +e
    lz4 -dc "$STOCK_RAMDISK_IMAGE" | cpio -idmu --quiet >/dev/null 2>&1
    status=$?
    set -e
    if [ "$status" -ne 0 ] && [ "$status" -ne 2 ]; then
        echo "ERROR: failed to inspect stock init_boot ramdisk (cpio exit $status)" >&2
        exit "$status"
    fi
)

if [ ! -x "$PREVIEW_ROOT_DIR/init" ]; then
    echo "ERROR: Stock ramdisk did not contain an executable /init" >&2
    exit 1
fi

PREVIEW_BUILD_PROP_PATH="$PREVIEW_ROOT_DIR/system/etc/ramdisk/build.prop"
BUILD_PROP_EXISTS="no"
BUILD_PROP_MODE_BEFORE=""
BUILD_PROP_VALUE_BEFORE=""
if [ -f "$PREVIEW_BUILD_PROP_PATH" ]; then
    BUILD_PROP_EXISTS="yes"
    BUILD_PROP_MODE_BEFORE="$(stat -c '%a' "$PREVIEW_BUILD_PROP_PATH")"
    BUILD_PROP_VALUE_BEFORE="$(read_prop_value "$PREVIEW_BUILD_PROP_PATH" "$RAMDISK_PROP_KEY")"
fi

STOCK_INIT_SHA256="$(sha256_file "$PREVIEW_ROOT_DIR/init")"
BUILD_PROP_CHANGED="no"
BUILD_PROP_MODE_AFTER="$BUILD_PROP_MODE_BEFORE"
BUILD_PROP_VALUE_AFTER="$BUILD_PROP_VALUE_BEFORE"
REBUILT_INIT_SHA256="$STOCK_INIT_SHA256"
INIT_CHANGED="no"
ARCHIVE_MUTATION_STRATEGY=""
FAKEROOT_USED="no"
AVB_FOOTER_PRESERVED="no"
PARTITION_SIZE=""
ORIGINAL_IMAGE_SIZE=""
ROLLBACK_INDEX=""
SALT=""
PARTITION_NAME=""
INIT_BOOT_OS_VERSION=""
INIT_BOOT_FINGERPRINT=""
INIT_BOOT_SECURITY_PATCH=""

if [ "$PROBE_MODE" = "ramdisk-build-prop" ]; then
    require_file "$CPIO_PATCHER"

    if [ "$BUILD_PROP_EXISTS" != "yes" ]; then
        echo "ERROR: Stock ramdisk build.prop not found: $PREVIEW_BUILD_PROP_PATH" >&2
        exit 1
    fi

    awk -F= -v OFS='=' -v key="$RAMDISK_PROP_KEY" -v value="$RAMDISK_PROP_VALUE" '
        $1 == key {
            print key, value
            seen=1
            next
        }
        { print }
        END {
            if (!seen) {
                exit 19
            }
        }
    ' "$PREVIEW_BUILD_PROP_PATH" >"$WORK_DIR/build.prop.modified" || {
        status=$?
        rm -f "$WORK_DIR/build.prop.modified"
        if [ "$status" -eq 19 ]; then
            echo "ERROR: Existing property not found in stock ramdisk build.prop: $RAMDISK_PROP_KEY" >&2
            exit 1
        fi
        exit "$status"
    }

    BUILD_PROP_VALUE_AFTER="$(read_prop_value "$WORK_DIR/build.prop.modified" "$RAMDISK_PROP_KEY")"
    if [ "$BUILD_PROP_VALUE_BEFORE" != "$BUILD_PROP_VALUE_AFTER" ]; then
        BUILD_PROP_CHANGED="yes"
    fi

    lz4 -dc "$STOCK_RAMDISK_IMAGE" >"$WORK_DIR/stock-ramdisk.cpio"
    python3 "$CPIO_PATCHER" \
        --input "$WORK_DIR/stock-ramdisk.cpio" \
        --output "$MERGED_CPIO" \
        --replace "system/etc/ramdisk/build.prop=$WORK_DIR/build.prop.modified"

    ARCHIVE_MUTATION_STRATEGY="newc-member-replace"
else
    require_command fakeroot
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
    echo "ERROR: Stock ramdisk did not contain an executable /init" >&2
    exit 1
fi

case "$PROBE_MODE" in
    init-wrapper-minimal-with-build-prop|init-wrapper-short-delay-with-build-prop|init-wrapper-uname-observe-with-build-prop|init-wrapper-private-mount-inventory-with-build-prop|init-wrapper-private-dev-tmpfs-isolation-with-build-prop|init-wrapper-private-proc-dev-tmpfs-substrate-with-build-prop|init-wrapper-private-proc-dev-tmpfs-substrate-observe-with-build-prop|init-wrapper-private-proc-dev-tmpfs-native-substrate-with-build-prop|init-wrapper-private-proc-dev-tmpfs-native-stage0-supervisor-with-build-prop|init-wrapper-preandroid-scout-with-build-prop)
    BUILD_PROP_PATH="system/etc/ramdisk/build.prop"
    if [ ! -f "\$BUILD_PROP_PATH" ]; then
        echo "ERROR: Stock ramdisk build.prop not found: \$BUILD_PROP_PATH" >&2
        exit 1
    fi
    BUILD_PROP_MODE="\$(stat -c '%a' "\$BUILD_PROP_PATH")"
    awk -F= -v OFS='=' -v key="$RAMDISK_PROP_KEY" -v value="$RAMDISK_PROP_VALUE" '
        \$1 == key {
            print key, value
            seen=1
            next
        }
        { print }
        END {
            if (!seen) {
                exit 19
            }
        }
    ' "\$BUILD_PROP_PATH" >"\$BUILD_PROP_PATH.tmp" || {
        status=\$?
        rm -f "\$BUILD_PROP_PATH.tmp"
        if [ "\$status" -eq 19 ]; then
            echo "ERROR: Existing property not found in stock ramdisk build.prop: $RAMDISK_PROP_KEY" >&2
            exit 1
        fi
        exit "\$status"
    }
    chmod "\$BUILD_PROP_MODE" "\$BUILD_PROP_PATH.tmp"
    mv "\$BUILD_PROP_PATH.tmp" "\$BUILD_PROP_PATH"
    ;;
esac

case "$PROBE_MODE" in
    init-wrapper)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mount cat sleep mkdir ls touch grep echo; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0099#third-temporary-boot-probe — the historical Nothing init_boot path used a wrapper around stock /init after boot.img-only cmdline control proved insufficient

PATH=/bin

mount -t proc proc /proc 2>/dev/null || true
mount -t sysfs sysfs /sys 2>/dev/null || true
mount -t devtmpfs devtmpfs /dev 2>/dev/null || true

log() {
    if [ -w /dev/kmsg ]; then
        echo "<6>EXPOSE-HOOK: \$*" >/dev/kmsg
    fi
}

log "init wrapper entered"

if [ -r /proc/cmdline ]; then
    log "cmdline=\$(cat /proc/cmdline)"
fi

if [ -x /init.expose-stock ]; then
    log "handoff target /init.expose-stock present"
else
    log "handoff target /init.expose-stock missing"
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

        exec /init.expose-stock "\$@"
EOS
        chmod 0755 init
        ;;
    init-wrapper-minimal-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mkdir mknod; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - this high-risk probe keeps
# stock /init handoff immediate while proving whether custom init_boot code runs.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-INITWRAP: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

log "event=entered"

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-short-delay-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mkdir mknod sleep; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - short no-mount PID 1 hold
# before stock /init handoff, isolating delay from pseudo-filesystem setup.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"
WRAPPER_DELAY_SECONDS="__WRAPPER_DELAY_SECONDS__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-DELAYWRAP: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

log "event=entered delay_seconds=\$WRAPPER_DELAY_SECONDS"

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log "event=sleep-before-handoff seconds=\$WRAPPER_DELAY_SECONDS"
    sleep "\$WRAPPER_DELAY_SECONDS"
    log "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__WRAPPER_DELAY_SECONDS__|$WRAPPER_DELAY_SECONDS|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-uname-observe-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mkdir mknod uname; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - one no-mount read-only
# observation before stock /init handoff.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-OBSWRAP: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

log "event=entered observation=uname"
log "uname=\$(uname -a 2>/dev/null || true)"

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-private-mount-inventory-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev expose-proc expose-sys expose-dev
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mkdir mknod mount umount head ls; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - private proc/sys/devtmpfs
# inventory before stock /init handoff, avoiding stock first-stage mountpoints.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-PRIVMOUNT: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

mount_one() {
    target="\$1"
    fstype="\$2"
    source="\$3"
    mkdir -p "\$target" 2>/dev/null || true
    if mount -t "\$fstype" "\$source" "\$target" 2>/dev/null; then
        log "mount target=\$target type=\$fstype result=mounted"
    else
        log "mount target=\$target type=\$fstype result=failed"
    fi
}

unmount_one() {
    target="\$1"
    if umount "\$target" 2>/dev/null; then
        log "umount target=\$target result=unmounted"
    else
        log "umount target=\$target result=skipped-or-failed"
    fi
}

log_lines() {
    label="\$1"
    path="\$2"
    limit="\$3"
    if [ -r "\$path" ]; then
        head -n "\$limit" "\$path" 2>/dev/null | while IFS= read -r line; do
            log "\$label=\$line"
        done
    else
        log "\$label=unreadable path=\$path"
    fi
}

log_list() {
    label="\$1"
    path="\$2"
    limit="\$3"
    if [ -d "\$path" ]; then
        ls -1 "\$path" 2>/dev/null | head -n "\$limit" | while IFS= read -r line; do
            log "\$label=\$line"
        done
    else
        log "\$label=missing path=\$path"
    fi
}

log "event=entered observation=private-mount-inventory"

mount_one /expose-proc proc proc
mount_one /expose-sys sysfs sysfs
mount_one /expose-dev devtmpfs devtmpfs

log_lines "cmdline" /expose-proc/cmdline 1
log_lines "mounts" /expose-proc/mounts 12
log_list "drm" /expose-sys/class/drm 30
log_list "graphics" /expose-sys/class/graphics 30
log_list "input_class" /expose-sys/class/input 40
log_list "block_by_name" /expose-dev/block/by-name 60

unmount_one /expose-dev
unmount_one /expose-sys
unmount_one /expose-proc

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-private-dev-tmpfs-isolation-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev expose-devtmp
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mkdir mknod mount umount ls chmod rm; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - isolate the /dev boundary
# by using a private tmpfs device skeleton, never canonical /dev or devtmpfs.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-PRIVDEV: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

log_list() {
    label="\$1"
    path="\$2"
    if [ -d "\$path" ]; then
        ls -l "\$path" 2>/dev/null | while IFS= read -r line; do
            log "\$label=\$line"
        done
    else
        log "\$label=missing path=\$path"
    fi
}

make_node() {
    path="\$1"
    major="\$2"
    minor="\$3"
    mode="\$4"
    rm -f "\$path" 2>/dev/null || true
    if mknod "\$path" c "\$major" "\$minor" 2>/dev/null; then
        chmod "\$mode" "\$path" 2>/dev/null || true
        log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=created"
    else
        log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=failed"
    fi
}

log "event=entered observation=private-dev-tmpfs-isolation"

mkdir -p /expose-devtmp 2>/dev/null || true
if mount -t tmpfs -o mode=0755,size=64k tmpfs /expose-devtmp 2>/dev/null; then
    log "mount target=/expose-devtmp type=tmpfs result=mounted"
    make_node /expose-devtmp/null 1 3 0666
    make_node /expose-devtmp/zero 1 5 0666
    make_node /expose-devtmp/random 1 8 0666
    make_node /expose-devtmp/urandom 1 9 0666
    make_node /expose-devtmp/kmsg 1 11 0600
    log_list "private_devtmp" /expose-devtmp
    if echo "<6>EXPOSE-PRIVDEVKMSG: tag=\$PROBE_TAG event=private-kmsg-write" >/expose-devtmp/kmsg 2>/dev/null; then
        log "private_kmsg path=/expose-devtmp/kmsg result=wrote"
    else
        log "private_kmsg path=/expose-devtmp/kmsg result=failed"
    fi
    if umount /expose-devtmp 2>/dev/null; then
        log "umount target=/expose-devtmp result=unmounted"
    else
        log "umount target=/expose-devtmp result=failed"
    fi
else
    log "mount target=/expose-devtmp type=tmpfs result=failed"
fi

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-private-proc-dev-tmpfs-substrate-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev expose-proc expose-devtmp
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mkdir mknod mount umount ls chmod rm head; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >bin/expose-substrate-helper <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - short-lived helper that
# proves a private proc + private device skeleton can support a tiny service.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

log() {
    echo "<6>EXPOSE-SUBSTRATE-HELPER: tag=\$PROBE_TAG \$*" >/expose-devtmp/kmsg 2>/dev/null || true
}

log "event=entered pid=\$\$ ppid=\${PPID:-unknown}"

if [ -r /expose-proc/self/status ]; then
    head -n 8 /expose-proc/self/status 2>/dev/null | while IFS= read -r line; do
        log "self_status=\$line"
    done
else
    log "self_status=unreadable path=/expose-proc/self/status"
fi

if [ -r /expose-proc/mounts ]; then
    head -n 8 /expose-proc/mounts 2>/dev/null | while IFS= read -r line; do
        log "mounts=\$line"
    done
else
    log "mounts=unreadable path=/expose-proc/mounts"
fi

for node in null zero random urandom kmsg; do
    if [ -e "/expose-devtmp/\$node" ]; then
        log "devnode name=\$node result=present"
    else
        log "devnode name=\$node result=missing"
    fi
done

log "event=exiting"
exit 0
EOS
        sed -i -e "s|__PROBE_TAG__|$PROBE_TAG|g" bin/expose-substrate-helper
        chmod 0755 bin/expose-substrate-helper

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - private proc + private
# tmpfs device substrate for one short-lived helper before stock init handoff.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-SUBSTRATE: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

unmount_one() {
    target="\$1"
    if umount "\$target" 2>/dev/null; then
        log "umount target=\$target result=unmounted"
    else
        log "umount target=\$target result=skipped-or-failed"
    fi
}

make_node() {
    path="\$1"
    major="\$2"
    minor="\$3"
    mode="\$4"
    rm -f "\$path" 2>/dev/null || true
    if mknod "\$path" c "\$major" "\$minor" 2>/dev/null; then
        chmod "\$mode" "\$path" 2>/dev/null || true
        log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=created"
    else
        log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=failed"
    fi
}

log "event=entered observation=private-proc-dev-tmpfs-substrate"

proc_mounted=no
dev_mounted=no
mkdir -p /expose-proc /expose-devtmp 2>/dev/null || true

if mount -t proc proc /expose-proc 2>/dev/null; then
    proc_mounted=yes
    log "mount target=/expose-proc type=proc result=mounted"
else
    log "mount target=/expose-proc type=proc result=failed"
fi

if mount -t tmpfs -o mode=0755,size=64k tmpfs /expose-devtmp 2>/dev/null; then
    dev_mounted=yes
    log "mount target=/expose-devtmp type=tmpfs result=mounted"
    make_node /expose-devtmp/null 1 3 0666
    make_node /expose-devtmp/zero 1 5 0666
    make_node /expose-devtmp/random 1 8 0666
    make_node /expose-devtmp/urandom 1 9 0666
    make_node /expose-devtmp/kmsg 1 11 0600
else
    log "mount target=/expose-devtmp type=tmpfs result=failed"
fi

if [ "\$proc_mounted" = yes ] && [ "\$dev_mounted" = yes ]; then
    /bin/sh /bin/expose-substrate-helper &
    helper_pid="\$!"
    log "helper event=started pid=\$helper_pid"
    wait "\$helper_pid"
    helper_status="\$?"
    log "helper event=exited pid=\$helper_pid status=\$helper_status"
else
    log "helper event=skipped proc_mounted=\$proc_mounted dev_mounted=\$dev_mounted"
fi

if [ "\$dev_mounted" = yes ]; then
    unmount_one /expose-devtmp
fi
if [ "\$proc_mounted" = yes ]; then
    unmount_one /expose-proc
fi

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-private-proc-dev-tmpfs-substrate-observe-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev expose-proc expose-devtmp
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mkdir mknod mount umount ls chmod rm head sleep; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >bin/expose-substrate-observe-helper <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - v2 observability helper
# keeps the private proc + private device substrate bounded and marker-rich.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

log_private() {
    echo "<6>EXPOSE-SUBSTRATE2-HELPER: tag=\$PROBE_TAG \$*" >/expose-devtmp/kmsg 2>/dev/null || true
}

log_private "event=entered pid=\$\$ ppid=\${PPID:-unknown}"

if [ -r /expose-proc/self/status ]; then
    head -n 12 /expose-proc/self/status 2>/dev/null | while IFS= read -r line; do
        log_private "self_status=\$line"
    done
else
    log_private "self_status=unreadable path=/expose-proc/self/status"
fi

if [ -r /expose-proc/mounts ]; then
    head -n 12 /expose-proc/mounts 2>/dev/null | while IFS= read -r line; do
        log_private "mounts=\$line"
    done
else
    log_private "mounts=unreadable path=/expose-proc/mounts"
fi

for node in null zero random urandom kmsg; do
    if [ -e "/expose-devtmp/\$node" ]; then
        log_private "devnode name=\$node result=present"
    else
        log_private "devnode name=\$node result=missing"
    fi
done

log_private "event=exiting"
exit 0
EOS
        sed -i -e "s|__PROBE_TAG__|$PROBE_TAG|g" bin/expose-substrate-observe-helper
        chmod 0755 bin/expose-substrate-observe-helper

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - v2 private proc + private
# tmpfs device substrate preserves the bounded helper but duplicates markers.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log_primary() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-SUBSTRATE2: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

log_private() {
    if [ -e /expose-devtmp/kmsg ]; then
        echo "<6>EXPOSE-SUBSTRATE2-PRIVATE: tag=\$PROBE_TAG \$*" >/expose-devtmp/kmsg 2>/dev/null || true
    fi
}

dual_log() {
    log_primary "\$*"
    log_private "\$*"
}

unmount_one() {
    target="\$1"
    if umount "\$target" 2>/dev/null; then
        dual_log "umount target=\$target result=unmounted"
    else
        dual_log "umount target=\$target result=skipped-or-failed"
    fi
}

make_node() {
    path="\$1"
    major="\$2"
    minor="\$3"
    mode="\$4"
    rm -f "\$path" 2>/dev/null || true
    if mknod "\$path" c "\$major" "\$minor" 2>/dev/null; then
        chmod "\$mode" "\$path" 2>/dev/null || true
        dual_log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=created"
    else
        dual_log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=failed"
    fi
}

log_primary "event=entered observation=private-proc-dev-tmpfs-substrate-observe"

proc_mounted=no
dev_mounted=no
mkdir -p /expose-proc /expose-devtmp 2>/dev/null || true

if mount -t proc proc /expose-proc 2>/dev/null; then
    proc_mounted=yes
    log_primary "mount target=/expose-proc type=proc result=mounted"
else
    log_primary "mount target=/expose-proc type=proc result=failed"
fi

if mount -t tmpfs -o mode=0755,size=64k tmpfs /expose-devtmp 2>/dev/null; then
    dev_mounted=yes
    log_primary "mount target=/expose-devtmp type=tmpfs result=mounted"
    make_node /expose-devtmp/null 1 3 0666
    make_node /expose-devtmp/zero 1 5 0666
    make_node /expose-devtmp/random 1 8 0666
    make_node /expose-devtmp/urandom 1 9 0666
    make_node /expose-devtmp/kmsg 1 11 0600
    dual_log "private_kmsg path=/expose-devtmp/kmsg result=available"
    if echo "<6>EXPOSE-SUBSTRATE2-PRIVATE: tag=\$PROBE_TAG event=private-kmsg-self-test" >/expose-devtmp/kmsg 2>/dev/null; then
        log_primary "private_kmsg path=/expose-devtmp/kmsg result=wrote"
    else
        log_primary "private_kmsg path=/expose-devtmp/kmsg result=failed"
    fi
else
    log_primary "mount target=/expose-devtmp type=tmpfs result=failed"
fi

if [ "\$proc_mounted" = yes ] && [ "\$dev_mounted" = yes ]; then
    dual_log "helper event=start-request"
    /bin/sh /bin/expose-substrate-observe-helper &
    helper_pid="\$!"
    dual_log "helper event=started pid=\$helper_pid"
    wait "\$helper_pid"
    helper_status="\$?"
    dual_log "helper event=exited pid=\$helper_pid status=\$helper_status"
else
    dual_log "helper event=skipped proc_mounted=\$proc_mounted dev_mounted=\$dev_mounted"
fi

dual_log "event=pre-handoff-hold seconds=2"
sleep 2

if [ "\$dev_mounted" = yes ]; then
    unmount_one /expose-devtmp
fi
if [ "\$proc_mounted" = yes ]; then
    unmount_one /expose-proc
fi

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log_primary "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log_primary "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-private-proc-dev-tmpfs-native-substrate-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev expose-proc expose-devtmp
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        install -m 0755 "$NATIVE_SUBSTRATE_HELPER_BINARY" bin/expose-substrate-native-helper
        for cmd in sh mkdir mknod mount umount chmod rm sleep; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - native helper variant of
# the proven private proc + private tmpfs device substrate.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log_primary() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-SUBSTRATE3: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

log_private() {
    if [ -e /expose-devtmp/kmsg ]; then
        echo "<6>EXPOSE-SUBSTRATE3-PRIVATE: tag=\$PROBE_TAG \$*" >/expose-devtmp/kmsg 2>/dev/null || true
    fi
}

dual_log() {
    log_primary "\$*"
    log_private "\$*"
}

unmount_one() {
    target="\$1"
    if umount "\$target" 2>/dev/null; then
        dual_log "umount target=\$target result=unmounted"
    else
        dual_log "umount target=\$target result=skipped-or-failed"
    fi
}

make_node() {
    path="\$1"
    major="\$2"
    minor="\$3"
    mode="\$4"
    rm -f "\$path" 2>/dev/null || true
    if mknod "\$path" c "\$major" "\$minor" 2>/dev/null; then
        chmod "\$mode" "\$path" 2>/dev/null || true
        dual_log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=created"
    else
        dual_log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=failed"
    fi
}

log_primary "event=entered observation=private-proc-dev-tmpfs-native-substrate"

proc_mounted=no
dev_mounted=no
mkdir -p /expose-proc /expose-devtmp 2>/dev/null || true

if mount -t proc proc /expose-proc 2>/dev/null; then
    proc_mounted=yes
    log_primary "mount target=/expose-proc type=proc result=mounted"
else
    log_primary "mount target=/expose-proc type=proc result=failed"
fi

if mount -t tmpfs -o mode=0755,size=64k tmpfs /expose-devtmp 2>/dev/null; then
    dev_mounted=yes
    log_primary "mount target=/expose-devtmp type=tmpfs result=mounted"
    make_node /expose-devtmp/null 1 3 0666
    make_node /expose-devtmp/zero 1 5 0666
    make_node /expose-devtmp/random 1 8 0666
    make_node /expose-devtmp/urandom 1 9 0666
    make_node /expose-devtmp/kmsg 1 11 0600
    dual_log "private_kmsg path=/expose-devtmp/kmsg result=available"
else
    log_primary "mount target=/expose-devtmp type=tmpfs result=failed"
fi

if [ "\$proc_mounted" = yes ] && [ "\$dev_mounted" = yes ]; then
    dual_log "native_helper event=start-request path=/bin/expose-substrate-native-helper"
    /bin/expose-substrate-native-helper &
    helper_pid="\$!"
    dual_log "native_helper event=started pid=\$helper_pid"
    wait "\$helper_pid"
    helper_status="\$?"
    dual_log "native_helper event=exited pid=\$helper_pid status=\$helper_status"
else
    dual_log "native_helper event=skipped proc_mounted=\$proc_mounted dev_mounted=\$dev_mounted"
fi

dual_log "event=pre-handoff-hold seconds=2"
sleep 2

if [ "\$dev_mounted" = yes ]; then
    unmount_one /expose-devtmp
fi
if [ "\$proc_mounted" = yes ]; then
    unmount_one /expose-proc
fi

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log_primary "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log_primary "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-private-proc-dev-tmpfs-native-stage0-supervisor-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev expose-proc expose-devtmp
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        install -m 0755 "$NATIVE_STAGE0_SUPERVISOR_BINARY" bin/expose-stage0-supervisor
        for cmd in sh mkdir mknod mount umount chmod rm; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - bounded native stage0
# supervisor inside the proven private proc + private tmpfs device substrate.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log_primary() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-STAGE0-WRAP: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

log_private() {
    if [ -e /expose-devtmp/kmsg ]; then
        echo "<6>EXPOSE-STAGE0-WRAP-PRIVATE: tag=\$PROBE_TAG \$*" >/expose-devtmp/kmsg 2>/dev/null || true
    fi
}

dual_log() {
    log_primary "\$*"
    log_private "\$*"
}

unmount_one() {
    target="\$1"
    if umount "\$target" 2>/dev/null; then
        dual_log "umount target=\$target result=unmounted"
    else
        dual_log "umount target=\$target result=skipped-or-failed"
    fi
}

make_node() {
    path="\$1"
    major="\$2"
    minor="\$3"
    mode="\$4"
    rm -f "\$path" 2>/dev/null || true
    if mknod "\$path" c "\$major" "\$minor" 2>/dev/null; then
        chmod "\$mode" "\$path" 2>/dev/null || true
        dual_log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=created"
    else
        dual_log "mknod path=\$path major=\$major minor=\$minor mode=\$mode result=failed"
    fi
}

log_primary "event=entered observation=private-proc-dev-tmpfs-native-stage0-supervisor"

proc_mounted=no
dev_mounted=no
mkdir -p /expose-proc /expose-devtmp 2>/dev/null || true

if mount -t proc proc /expose-proc 2>/dev/null; then
    proc_mounted=yes
    log_primary "mount target=/expose-proc type=proc result=mounted"
else
    log_primary "mount target=/expose-proc type=proc result=failed"
fi

if mount -t tmpfs -o mode=0755,size=64k tmpfs /expose-devtmp 2>/dev/null; then
    dev_mounted=yes
    log_primary "mount target=/expose-devtmp type=tmpfs result=mounted"
    make_node /expose-devtmp/null 1 3 0666
    make_node /expose-devtmp/zero 1 5 0666
    make_node /expose-devtmp/random 1 8 0666
    make_node /expose-devtmp/urandom 1 9 0666
    make_node /expose-devtmp/kmsg 1 11 0600
    dual_log "private_kmsg path=/expose-devtmp/kmsg result=available"
else
    log_primary "mount target=/expose-devtmp type=tmpfs result=failed"
fi

if [ "\$proc_mounted" = yes ] && [ "\$dev_mounted" = yes ]; then
    dual_log "stage0 event=start-request path=/bin/expose-stage0-supervisor"
    /bin/expose-stage0-supervisor &
    stage0_pid="\$!"
    dual_log "stage0 event=started pid=\$stage0_pid"
    wait "\$stage0_pid"
    stage0_status="\$?"
    dual_log "stage0 event=exited pid=\$stage0_pid status=\$stage0_status"
else
    dual_log "stage0 event=skipped proc_mounted=\$proc_mounted dev_mounted=\$dev_mounted"
fi

if [ "\$dev_mounted" = yes ]; then
    unmount_one /expose-devtmp
fi
if [ "\$proc_mounted" = yes ]; then
    unmount_one /expose-proc
fi

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log_primary "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log_primary "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    init-wrapper-preandroid-scout-with-build-prop)
        mv init "$STOCK_INIT_BACKUP_NAME"
        mkdir -p bin dev proc sys tmp config
        install -m 0755 "$BUSYBOX_BIN" bin/busybox
        for cmd in sh mkdir mknod mount cat uname ls sleep head; do
            ln -sf busybox "bin/\$cmd"
        done

        cat >init <<'EOS'
#!/bin/sh
# @ref LLP 0114#m6-early-userspace-init_boot-gate - timed pre-Android scout
# runs as PID 1, gathers early hardware inventory, then returns to stock init.

PATH=/bin
PROBE_TAG="__PROBE_TAG__"
SCOUT_DELAY_SECONDS="__SCOUT_DELAY_SECONDS__"

ensure_kmsg() {
    [ -e /dev/kmsg ] && return 0
    mkdir -p /dev 2>/dev/null || true
    mknod /dev/kmsg c 1 11 2>/dev/null || true
    [ -e /dev/kmsg ]
}

log() {
    if ensure_kmsg; then
        echo "<6>EXPOSE-SCOUT: tag=\$PROBE_TAG \$*" >/dev/kmsg 2>/dev/null || true
    fi
}

mount_one() {
    target="\$1"
    fstype="\$2"
    source="\$3"
    mkdir -p "\$target" 2>/dev/null || true
    if mount -t "\$fstype" "\$source" "\$target" 2>/dev/null; then
        log "mount target=\$target type=\$fstype result=mounted"
    else
        log "mount target=\$target type=\$fstype result=skipped-or-failed"
    fi
}

log_lines() {
    label="\$1"
    path="\$2"
    limit="\$3"
    if [ -r "\$path" ]; then
        head -n "\$limit" "\$path" 2>/dev/null | while IFS= read -r line; do
            log "\$label=\$line"
        done
    else
        log "\$label=unreadable path=\$path"
    fi
}

log_list() {
    label="\$1"
    path="\$2"
    limit="\$3"
    if [ -d "\$path" ]; then
        ls -1 "\$path" 2>/dev/null | head -n "\$limit" | while IFS= read -r line; do
            log "\$label=\$line"
        done
    else
        log "\$label=missing path=\$path"
    fi
}

log "event=entered delay_seconds=\$SCOUT_DELAY_SECONDS"

mount_one /proc proc proc
mount_one /sys sysfs sysfs
mount_one /dev devtmpfs devtmpfs
mount_one /tmp tmpfs tmpfs

log "uname=\$(uname -a 2>/dev/null || true)"
log_lines "cmdline" /proc/cmdline 1
log_lines "mounts" /proc/mounts 12
log_lines "input" /proc/bus/input/devices 30
log_list "drm" /sys/class/drm 30
log_list "graphics" /sys/class/graphics 30
log_list "input_class" /sys/class/input 40
log_list "block_by_name" /dev/block/by-name 60
log_list "usb_gadget" /config/usb_gadget 30
log_list "sys_kernel_config" /sys/kernel/config 30

if [ -x /__STOCK_INIT_BACKUP_NAME__ ]; then
    log "event=sleep-before-handoff seconds=\$SCOUT_DELAY_SECONDS"
    sleep "\$SCOUT_DELAY_SECONDS"
    log "event=handoff target=/__STOCK_INIT_BACKUP_NAME__"
    exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
fi

log "event=missing-target target=/__STOCK_INIT_BACKUP_NAME__"
exec /__STOCK_INIT_BACKUP_NAME__ "\$@"
EOS
        sed -i \
            -e "s|__PROBE_TAG__|$PROBE_TAG|g" \
            -e "s|__SCOUT_DELAY_SECONDS__|$SCOUT_DELAY_SECONDS|g" \
            -e "s|__STOCK_INIT_BACKUP_NAME__|$STOCK_INIT_BACKUP_NAME|g" \
            init
        chmod 0755 init
        ;;
    *)
        echo "ERROR: Unsupported PROBE_MODE: $PROBE_MODE" >&2
        echo "Use PROBE_MODE=init-wrapper, init-wrapper-minimal-with-build-prop, init-wrapper-short-delay-with-build-prop, init-wrapper-uname-observe-with-build-prop, init-wrapper-private-mount-inventory-with-build-prop, init-wrapper-private-dev-tmpfs-isolation-with-build-prop, init-wrapper-private-proc-dev-tmpfs-substrate-with-build-prop, init-wrapper-private-proc-dev-tmpfs-substrate-observe-with-build-prop, init-wrapper-private-proc-dev-tmpfs-native-substrate-with-build-prop, init-wrapper-private-proc-dev-tmpfs-native-stage0-supervisor-with-build-prop, init-wrapper-preandroid-scout-with-build-prop, or ramdisk-build-prop." >&2
        exit 1
        ;;
esac

find . -print0 | cpio --null -o --format=newc >"$MERGED_CPIO"
EOF
    chmod 0755 "$FAKEROOT_SCRIPT"

    fakeroot -s "$FAKEROOT_STATE_FILE" bash "$FAKEROOT_SCRIPT"
    FAKEROOT_USED="yes"
    ARCHIVE_MUTATION_STRATEGY="filesystem-repack"

    BUILD_PROP_PATH="$ROOT_DIR/system/etc/ramdisk/build.prop"
    if [ -f "$BUILD_PROP_PATH" ]; then
        BUILD_PROP_MODE_AFTER="$(stat -c '%a' "$BUILD_PROP_PATH")"
        BUILD_PROP_VALUE_AFTER="$(read_prop_value "$BUILD_PROP_PATH" "$RAMDISK_PROP_KEY")"
    fi

    if [ "$BUILD_PROP_VALUE_BEFORE" != "$BUILD_PROP_VALUE_AFTER" ]; then
        BUILD_PROP_CHANGED="yes"
    fi

    REBUILT_INIT_SHA256="$(sha256_file "$ROOT_DIR/init")"
    if [ "$STOCK_INIT_SHA256" != "$REBUILT_INIT_SHA256" ]; then
        INIT_CHANGED="yes"
    fi
fi

lz4 -l -z -f "$MERGED_CPIO" "$MERGED_RAMDISK" >/dev/null

MKBOOTIMG_STRATEGY="stock-init_boot-args"
declare -a MKBOOTIMG_ARGS=()
mkdir -p "$UNPACK_DIR"
unpack_bootimg --boot_img "$STOCK_INIT_BOOT_IMAGE" --out "$UNPACK_DIR" --format=mkbootimg -0 >"$WORK_DIR/mkbootimg.args"
while IFS= read -r -d '' arg; do
    MKBOOTIMG_ARGS+=("$arg")
done <"$WORK_DIR/mkbootimg.args"

if [ "${#MKBOOTIMG_ARGS[@]}" -eq 0 ]; then
    echo "ERROR: Could not recover mkbootimg arguments from $STOCK_INIT_BOOT_IMAGE" >&2
    exit 1
fi

set_mkbootimg_arg "--ramdisk" "$MERGED_RAMDISK"
set_mkbootimg_arg "--output" "$OUTPUT_IMAGE"

"${AVBTOOL[@]}" info_image --image "$STOCK_INIT_BOOT_IMAGE" >"$AVB_INFO_FILE"

PARTITION_SIZE="$(parse_avb_value "Image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ORIGINAL_IMAGE_SIZE="$(parse_avb_value "Original image size" "$AVB_INFO_FILE" | awk '{ print $1 }')"
ROLLBACK_INDEX="$(parse_avb_value "Rollback Index" "$AVB_INFO_FILE" | awk '{ print $1 }')"
SALT="$(sed -n 's/^      Salt: *//p' "$AVB_INFO_FILE" | head -1)"
PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$AVB_INFO_FILE" | head -1)"
INIT_BOOT_OS_VERSION="$(parse_avb_prop "com.android.build.init_boot.os_version" "$AVB_INFO_FILE")"
INIT_BOOT_FINGERPRINT="$(parse_avb_prop "com.android.build.init_boot.fingerprint" "$AVB_INFO_FILE")"
INIT_BOOT_SECURITY_PATCH="$(parse_avb_prop "com.android.build.init_boot.security_patch" "$AVB_INFO_FILE")"

if [ -z "$PARTITION_SIZE" ] || [ -z "$ORIGINAL_IMAGE_SIZE" ] || [ -z "$ROLLBACK_INDEX" ] || [ -z "$SALT" ] || [ -z "$PARTITION_NAME" ]; then
    echo "ERROR: Could not parse required AVB footer metadata from $STOCK_INIT_BOOT_IMAGE" >&2
    exit 1
fi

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

"${AVBTOOL[@]}" info_image --image "$OUTPUT_IMAGE" >"$OUTPUT_AVB_INFO_FILE"
AVB_FOOTER_PRESERVED="yes"

require_file "$OUTPUT_IMAGE"

OUTPUT_IMAGE_SHA256="$(sha256_file "$OUTPUT_IMAGE")"

{
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "probe_mode=$PROBE_MODE"
    echo "probe_tag=$PROBE_TAG"
    echo "stock_init_boot_image=$STOCK_INIT_BOOT_IMAGE"
    echo "stock_ramdisk_image=$STOCK_RAMDISK_IMAGE"
    echo "mkbootimg_strategy=$MKBOOTIMG_STRATEGY"
    echo "archive_mutation_strategy=$ARCHIVE_MUTATION_STRATEGY"
    echo "output_image=$OUTPUT_IMAGE"
    echo "output_image_sha256=$OUTPUT_IMAGE_SHA256"
    echo "summary_file=$SUMMARY_FILE"
    echo "avb_footer_preserved=$AVB_FOOTER_PRESERVED"
    echo "bootability_status=offline-build-only"
    echo "avbtool_source=$AVBTOOL_SOURCE"
    echo "avb_partition_name=$PARTITION_NAME"
    echo "avb_partition_size=$PARTITION_SIZE"
    echo "avb_original_image_size=$ORIGINAL_IMAGE_SIZE"
    echo "avb_rollback_index=$ROLLBACK_INDEX"
    echo "avb_init_boot_os_version=$INIT_BOOT_OS_VERSION"
    echo "avb_init_boot_fingerprint=$INIT_BOOT_FINGERPRINT"
    echo "avb_init_boot_security_patch=$INIT_BOOT_SECURITY_PATCH"
    echo "stock_init_sha256=$STOCK_INIT_SHA256"
    echo "rebuilt_init_sha256=$REBUILT_INIT_SHA256"
    echo "init_changed=$INIT_CHANGED"
    echo "build_prop_path=system/etc/ramdisk/build.prop"
    echo "build_prop_exists=$BUILD_PROP_EXISTS"
    echo "build_prop_changed=$BUILD_PROP_CHANGED"
    echo "build_prop_mode_before=$BUILD_PROP_MODE_BEFORE"
    echo "build_prop_mode_after=$BUILD_PROP_MODE_AFTER"
    echo "ramdisk_prop_key=$RAMDISK_PROP_KEY"
    echo "ramdisk_prop_value_before=$BUILD_PROP_VALUE_BEFORE"
    echo "ramdisk_prop_value_after=$BUILD_PROP_VALUE_AFTER"
    echo "wrapper_delay_seconds=$WRAPPER_DELAY_SECONDS"
    echo "scout_delay_seconds=$SCOUT_DELAY_SECONDS"
    echo "native_helper_cc=$NATIVE_HELPER_CC"
    echo "native_substrate_helper_source=$NATIVE_SUBSTRATE_HELPER_SOURCE"
    echo "native_substrate_helper_binary=$NATIVE_SUBSTRATE_HELPER_BINARY"
    echo "native_substrate_helper_sha256=$NATIVE_SUBSTRATE_HELPER_SHA256"
    echo "native_stage0_supervisor_source=$NATIVE_STAGE0_SUPERVISOR_SOURCE"
    echo "native_stage0_supervisor_binary=$NATIVE_STAGE0_SUPERVISOR_BINARY"
    echo "native_stage0_supervisor_sha256=$NATIVE_STAGE0_SUPERVISOR_SHA256"
    echo "native_stage0_dwell_seconds=$NATIVE_STAGE0_DWELL_SECONDS"
    echo "native_stage0_child_seconds=$NATIVE_STAGE0_CHILD_SECONDS"
    echo "native_stage0_heartbeat_seconds=$NATIVE_STAGE0_HEARTBEAT_SECONDS"
    echo "fakeroot_used=$FAKEROOT_USED"
    echo "verify_info_file=$VERIFY_INFO_FILE"
    echo "avb_info_file=$AVB_INFO_FILE"
    echo "output_avb_info_file=$OUTPUT_AVB_INFO_FILE"
} >"$SUMMARY_FILE"

echo "Built Nothing init_boot probe image:"
echo "  stock init_boot: $STOCK_INIT_BOOT_IMAGE"
echo "  stock ramdisk:   $STOCK_RAMDISK_IMAGE"
echo "  probe mode:      $PROBE_MODE"
echo "  output image:    $OUTPUT_IMAGE"
echo "  summary:         $SUMMARY_FILE"
cat "$SUMMARY_FILE"
