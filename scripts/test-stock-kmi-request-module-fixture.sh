#!/usr/bin/env bash
# Expose OS - host-safe stock-KMI request_module-during-init fixture.
# @ref LLP 0137#stock-kmi-kernel-module-contract — prove construction-time
# autoload sealing with a real module-init request path.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || {
    cd "$SCRIPT_DIR/.." && pwd
})"
FIXTURE_DIR="$REPO_ROOT/src/phase0/nothing-builtin-init/modules/stock-kmi-fixtures"
TRIGGER_SOURCE="$FIXTURE_DIR/expose_stock_kmi_autoload_trigger.c"
TARGET_SOURCE="$FIXTURE_DIR/expose_stock_kmi_autoload_target.c"
KBUILD_FILE="$FIXTURE_DIR/Makefile"
BACKEND_SOURCE="$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/stock_kmi_linux.c"
CORE_SOURCE="$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/stock_kmi.c"
TARGET_REQUEST="expose_stock_kmi_autoload_target"
TARGET_MARKER="324508639"
FIXTURE_TMP_ROOT=""

mode="static"

cleanup_fixture_tmp() {
    if [ -n "${FIXTURE_TMP_ROOT:-}" ] && [ -d "$FIXTURE_TMP_ROOT" ]; then
        rm -rf -- "$FIXTURE_TMP_ROOT"
    fi
}

trap cleanup_fixture_tmp EXIT

usage() {
    cat <<'EOF'
Usage: scripts/test-stock-kmi-request-module-fixture.sh [--static|--build|--qemu]

  --static  Source-validate only; never compile or run a guest (default).
  --build   Build both fixtures against EXPOSE_STOCK_KMI_KERNEL_BUILD in a
            temporary directory; never load them.
  --qemu    Build and run fresh QEMU negative-control and sealed-control guests.

QEMU mode also requires EXPOSE_STOCK_KMI_KERNEL_IMAGE,
EXPOSE_STOCK_KMI_BUSYBOX, and optionally EXPOSE_STOCK_KMI_QEMU_BIN and
EXPOSE_STOCK_KMI_TIMEOUT_BIN. It never loads modules on the host.
EOF
}

die() {
    echo "FAIL stock-kmi-request-module-fixture: $*" >&2
    exit 1
}

require_file() {
    [ -f "$1" ] || die "missing required file: $1"
}

require_executable() {
    [ -x "$1" ] || die "required executable is missing or not executable: $1"
}

require_command() {
    command -v "$1" >/dev/null 2>&1 ||
        die "missing required command: $1"
}

source_has() {
    local file="$1"
    local needle="$2"
    local label="$3"

    grep -Fq "$needle" "$file" ||
        die "$label (missing '$needle' in ${file#"$REPO_ROOT"/})"
}

static_check() {
    require_file "$TRIGGER_SOURCE"
    require_file "$TARGET_SOURCE"
    require_file "$KBUILD_FILE"
    require_file "$BACKEND_SOURCE"
    require_file "$CORE_SOURCE"

    source_has "$TRIGGER_SOURCE" \
        "request_module(EXPOSE_AUTOLOAD_REQUEST)" \
        "trigger does not call request_module from its init path"
    source_has "$TRIGGER_SOURCE" \
        "#define EXPOSE_AUTOLOAD_REQUEST \"$TARGET_REQUEST\"" \
        "trigger request name drifted"
    source_has "$TRIGGER_SOURCE" \
        "module_init(expose_stock_kmi_autoload_trigger_init)" \
        "trigger module_init registration missing"
    source_has "$TRIGGER_SOURCE" \
        "module_param(request_result, int, 0444)" \
        "trigger request-result attestation parameter missing"
    source_has "$TRIGGER_SOURCE" \
        'MODULE_LICENSE("GPL")' \
        "trigger is not GPL-licensed"
    source_has "$TRIGGER_SOURCE" \
        "@ref LLP 0137#stock-kmi-kernel-module-contract" \
        "trigger LLP reference missing"

    source_has "$TARGET_SOURCE" \
        "#define EXPOSE_AUTOLOAD_TARGET_MARKER $TARGET_MARKER" \
        "target marker drifted"
    source_has "$TARGET_SOURCE" \
        "module_param(init_marker, int, 0444)" \
        "target init-marker attestation parameter missing"
    source_has "$TARGET_SOURCE" \
        "module_init(expose_stock_kmi_autoload_target_init)" \
        "target module_init registration missing"
    source_has "$TARGET_SOURCE" \
        'MODULE_ALIAS("expose_stock_kmi_autoload_target")' \
        "target module alias missing"
    source_has "$TARGET_SOURCE" \
        'MODULE_LICENSE("GPL")' \
        "target is not GPL-licensed"
    source_has "$TARGET_SOURCE" \
        "@ref LLP 0137#stock-kmi-kernel-module-contract" \
        "target LLP reference missing"

    source_has "$KBUILD_FILE" \
        "obj-m += expose_stock_kmi_autoload_trigger.o" \
        "trigger missing from fixture Kbuild"
    source_has "$KBUILD_FILE" \
        "obj-m += expose_stock_kmi_autoload_target.o" \
        "target missing from fixture Kbuild"

    source_has "$BACKEND_SOURCE" \
        "/events/module/module_request/enable" \
        "production loader does not arm the module_request tracepoint"
    source_has "$BACKEND_SOURCE" \
        "stock_kmi_trace_count_requests(&request_count)" \
        "production loader does not read back request_module attempts"
    source_has "$BACKEND_SOURCE" \
        "SKMI_MODULE_SIGNATURE_MISMATCH" \
        "production loader does not attest the patched module-load record"
    source_has "$CORE_SOURCE" \
        "SKMI_FAIL_AUTOLOAD_ATTEMPT" \
        "portable transaction does not map an observed request to fatal recovery"
}

prepare_module_build() {
    local work_root="$1"
    local kernel_build="${EXPOSE_STOCK_KMI_KERNEL_BUILD:-}"
    local module_source="$work_root/module-source"

    [ -n "$kernel_build" ] ||
        die "EXPOSE_STOCK_KMI_KERNEL_BUILD is required for $mode mode"
    require_file "$kernel_build/Makefile"
    require_command make

    mkdir -p "$module_source"
    cp "$FIXTURE_DIR"/*.c "$KBUILD_FILE" "$module_source/"
    make -s -C "$kernel_build" M="$module_source" modules

    require_file "$module_source/expose_stock_kmi_autoload_trigger.ko"
    require_file "$module_source/expose_stock_kmi_autoload_target.ko"
    printf '%s\n' "$module_source"
}

write_guest_files() {
    local guest_root="$1"

    mkdir -p \
        "$guest_root/bin" \
        "$guest_root/dev" \
        "$guest_root/fixtures" \
        "$guest_root/proc" \
        "$guest_root/run" \
        "$guest_root/sbin" \
        "$guest_root/sys"

    cp "$EXPOSE_STOCK_KMI_BUSYBOX" "$guest_root/bin/busybox"
    chmod 0755 "$guest_root/bin/busybox"
    ln -s ../bin/busybox "$guest_root/bin/sh"
    ln -s ../bin/busybox "$guest_root/bin/mount"
    ln -s ../bin/busybox "$guest_root/bin/insmod"
    ln -s ../bin/busybox "$guest_root/sbin/poweroff"

    cat >"$guest_root/sbin/modprobe" <<'GUEST_MODPROBE'
#!/bin/sh
echo "invoked:$*" >>/run/expose-autoload-helper.log
requested=
for argument do
    requested="$argument"
done
[ "$requested" = "expose_stock_kmi_autoload_target" ] || exit 64
/bin/insmod /fixtures/expose_stock_kmi_autoload_target.ko
GUEST_MODPROBE
    chmod 0755 "$guest_root/sbin/modprobe"

    cat >"$guest_root/init" <<'GUEST_INIT'
#!/bin/sh

/bin/mount -t proc proc /proc
/bin/mount -t sysfs sysfs /sys
/bin/mount -t devtmpfs devtmpfs /dev
/bin/mount -t tracefs tracefs /sys/kernel/tracing
exec </dev/console >/dev/console 2>&1

case_name="$(/bin/busybox sed -n 's/.*expose_stock_kmi_case=\([^ ]*\).*/\1/p' /proc/cmdline)"
: >/run/expose-autoload-helper.log
/bin/busybox mkdir /sys/kernel/tracing/instances/expose-stock-kmi-fixture
trace_instance=/sys/kernel/tracing/instances/expose-stock-kmi-fixture
printf '0\n' >"$trace_instance/tracing_on"
printf '\n' >"$trace_instance/trace"
printf '1\n' >"$trace_instance/events/module/module_request/enable"
printf '1\n' >"$trace_instance/tracing_on"
trace_enable="$(/bin/busybox cat "$trace_instance/events/module/module_request/enable" 2>/dev/null)"
trace_on="$(/bin/busybox cat "$trace_instance/tracing_on" 2>/dev/null)"

if [ "$case_name" = "negative" ]; then
    printf '%s\n' /sbin/modprobe >/proc/sys/kernel/modprobe
elif [ "$case_name" = "sealed" ]; then
    printf '\n' >/proc/sys/kernel/modprobe
else
    echo "EXPOSE_STOCK_KMI_RESULT case=$case_name verdict=FAIL reason=bad_case"
    /sbin/poweroff -f
    while :; do :; done
fi

modprobe_value="$(/bin/busybox cat /proc/sys/kernel/modprobe 2>/dev/null)"
/bin/insmod /fixtures/expose_stock_kmi_autoload_trigger.ko
trigger_status=$?
trace_request_count="$(/bin/busybox grep -c 'module_request:' "$trace_instance/trace" 2>/dev/null)"

helper_invoked=0
[ -s /run/expose-autoload-helper.log ] && helper_invoked=1

target_loaded=0
target_marker=missing
if [ -d /sys/module/expose_stock_kmi_autoload_target ]; then
    target_loaded=1
    target_marker="$(/bin/busybox cat /sys/module/expose_stock_kmi_autoload_target/parameters/init_marker 2>/dev/null)"
fi

trigger_result=missing
if [ -r /sys/module/expose_stock_kmi_autoload_trigger/parameters/request_result ]; then
    trigger_result="$(/bin/busybox cat /sys/module/expose_stock_kmi_autoload_trigger/parameters/request_result)"
fi

verdict=FAIL
if [ "$case_name" = "negative" ] &&
        [ "$modprobe_value" = "/sbin/modprobe" ] &&
        [ "$trace_enable" = "1" ] &&
        [ "$trace_on" = "1" ] &&
        [ "$trace_request_count" -ge 1 ] &&
        [ "$trigger_status" -eq 0 ] &&
        [ "$trigger_result" = "0" ] &&
        [ "$helper_invoked" -eq 1 ] &&
        [ "$target_loaded" -eq 1 ] &&
        [ "$target_marker" = "324508639" ]; then
    verdict=PASS
elif [ "$case_name" = "sealed" ] &&
        [ -z "$modprobe_value" ] &&
        [ "$trace_enable" = "1" ] &&
        [ "$trace_on" = "1" ] &&
        [ "$trace_request_count" -ge 1 ] &&
        [ "$trigger_status" -eq 0 ] &&
        [ "$trigger_result" != "0" ] &&
        [ "$trigger_result" != "missing" ] &&
        [ "$helper_invoked" -eq 0 ] &&
        [ "$target_loaded" -eq 0 ]; then
    verdict=PASS
fi

echo "EXPOSE_STOCK_KMI_RESULT case=$case_name verdict=$verdict modprobe=$modprobe_value trace_requests=$trace_request_count trigger_status=$trigger_status trigger_result=$trigger_result helper_invoked=$helper_invoked target_loaded=$target_loaded target_marker=$target_marker"
/bin/busybox sync
/sbin/poweroff -f
while :; do :; done
GUEST_INIT
    chmod 0755 "$guest_root/init"
}

run_qemu_case() {
    local case_name="$1"
    local initramfs="$2"
    local output_log="$3"
    local qemu_bin="$EXPOSE_STOCK_KMI_QEMU_BIN"
    local timeout_bin="$EXPOSE_STOCK_KMI_TIMEOUT_BIN"
    local timeout_seconds="${EXPOSE_STOCK_KMI_QEMU_TIMEOUT_SECONDS:-60}"
    local rc

    set +e
    "$timeout_bin" "$timeout_seconds" "$qemu_bin" \
        -machine accel=tcg \
        -cpu max \
        -m 256M \
        -smp 1 \
        -kernel "$EXPOSE_STOCK_KMI_KERNEL_IMAGE" \
        -initrd "$initramfs" \
        -append "console=ttyS0 rdinit=/init panic=-1 expose_stock_kmi_case=$case_name" \
        -nographic \
        -no-reboot \
        >"$output_log" 2>&1
    rc=$?
    set -e

    if [ "$rc" -eq 124 ]; then
        die "QEMU $case_name control timed out after ${timeout_seconds}s"
    fi
    if ! grep -Fq \
            "EXPOSE_STOCK_KMI_RESULT case=$case_name verdict=PASS" \
            "$output_log"; then
        tail -40 "$output_log" >&2
        die "QEMU $case_name control did not report PASS (qemu rc=$rc)"
    fi
}

run_build_or_qemu() {
    local tmp_root
    local module_source
    local guest_root
    local initramfs

    tmp_root="$(mktemp -d "${TMPDIR:-/tmp}/expose-stock-kmi-autoload.XXXXXX")"
    FIXTURE_TMP_ROOT="$tmp_root"
    module_source="$(prepare_module_build "$tmp_root")"

    if [ "$mode" = "build" ]; then
        echo "PASS stock-kmi-request-module-fixture build-only"
        return
    fi

    : "${EXPOSE_STOCK_KMI_KERNEL_IMAGE:?EXPOSE_STOCK_KMI_KERNEL_IMAGE is required}"
    : "${EXPOSE_STOCK_KMI_BUSYBOX:?EXPOSE_STOCK_KMI_BUSYBOX is required}"
    EXPOSE_STOCK_KMI_QEMU_BIN="${EXPOSE_STOCK_KMI_QEMU_BIN:-qemu-system-x86_64}"
    EXPOSE_STOCK_KMI_TIMEOUT_BIN="${EXPOSE_STOCK_KMI_TIMEOUT_BIN:-timeout}"

    require_file "$EXPOSE_STOCK_KMI_KERNEL_IMAGE"
    require_executable "$EXPOSE_STOCK_KMI_BUSYBOX"
    require_command "$EXPOSE_STOCK_KMI_QEMU_BIN"
    require_command "$EXPOSE_STOCK_KMI_TIMEOUT_BIN"
    require_command cpio
    require_command gzip
    require_command file
    file "$EXPOSE_STOCK_KMI_BUSYBOX" | grep -qi "statically linked" ||
        die "EXPOSE_STOCK_KMI_BUSYBOX must be statically linked"

    guest_root="$tmp_root/guest-root"
    write_guest_files "$guest_root"
    cp \
        "$module_source/expose_stock_kmi_autoload_trigger.ko" \
        "$module_source/expose_stock_kmi_autoload_target.ko" \
        "$guest_root/fixtures/"

    initramfs="$tmp_root/stock-kmi-autoload-initramfs.cpio.gz"
    (
        cd "$guest_root"
        find . -print0 |
            cpio --null -o --format=newc --owner=0:0 2>/dev/null
    ) | gzip -n >"$initramfs"

    run_qemu_case negative "$initramfs" "$tmp_root/qemu-negative.log"
    run_qemu_case sealed "$initramfs" "$tmp_root/qemu-sealed.log"
    echo "PASS stock-kmi-request-module-fixture qemu-negative-and-sealed"
}

case "${1:-}" in
    "")
        ;;
    --static)
        mode="static"
        ;;
    --build)
        mode="build"
        ;;
    --qemu)
        mode="qemu"
        ;;
    -h|--help)
        usage
        exit 0
        ;;
    *)
        usage >&2
        die "unknown argument: $1"
        ;;
esac

[ "$#" -le 1 ] || die "only one mode argument is accepted"

static_check
if [ "$mode" = "static" ]; then
    echo "PASS stock-kmi-request-module-fixture static-only"
else
    run_build_or_qemu
fi
