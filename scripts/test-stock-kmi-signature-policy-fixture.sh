#!/usr/bin/env bash
# Host-safe Android GKI MODULE_SIG_PROTECT positive/negative fixture.
# @ref LLP 0137#stock-kmi-kernel-module-contract — protected-symbol denial
# and the expected unsigned-module class require an executable fixture.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || {
    cd "$SCRIPT_DIR/.." && pwd
})"
FIXTURE_DIR="$REPO_ROOT/src/phase0/nothing-builtin-init/modules/stock-kmi-fixtures"
POSITIVE_SOURCE="$FIXTURE_DIR/expose_stock_kmi_unsigned_control.c"
NEGATIVE_SOURCE="$FIXTURE_DIR/expose_stock_kmi_protected_export.c"
KBUILD_FILE="$FIXTURE_DIR/Makefile"
SIG_TRACE_PATCH="$REPO_ROOT/scripts/kernel-patches/nothing-phone-stock-kmi-sig-ok-trace.patch"
mode=static
fixture_tmp=""

cleanup() {
    if [ -n "$fixture_tmp" ] && [ -d "$fixture_tmp" ]; then
        rm -rf -- "$fixture_tmp"
    fi
}
trap cleanup EXIT

die() {
    echo "FAIL stock-kmi-signature-policy-fixture: $*" >&2
    exit 1
}

source_has() {
    grep -Fq "$2" "$1" ||
        die "$3 (missing '$2' in ${1#"$REPO_ROOT"/})"
}

config_has() {
    grep -Eq "^$2$" "$1" ||
        die "$3 (expected '$2' in $1)"
}

usage() {
    cat <<'EOF'
Usage: scripts/test-stock-kmi-signature-policy-fixture.sh [--static|--build|--qemu]

  --static  Validate the fixture and production policy sources only (default).
  --build   Build both modules against EXPOSE_STOCK_KMI_KERNEL_BUILD only.
  --qemu    Build and run one disposable x86_64 guest whose exact kernel has
            CONFIG_MODULE_SIG_PROTECT=y, CONFIG_RFKILL=m, the production
            sig_ok trace extension, and a protected rfkill_alloc export.

QEMU mode additionally requires EXPOSE_STOCK_KMI_KERNEL_IMAGE and a static
EXPOSE_STOCK_KMI_BUSYBOX. It never inserts a module on the host.
EOF
}

static_check() {
    [ -f "$POSITIVE_SOURCE" ] || die "missing positive module source"
    [ -f "$NEGATIVE_SOURCE" ] || die "missing negative module source"
    [ -f "$KBUILD_FILE" ] || die "missing fixture Makefile"
    [ -f "$SIG_TRACE_PATCH" ] || die "missing sig_ok trace patch"

    source_has "$POSITIVE_SOURCE" \
        "static int __init expose_stock_kmi_unsigned_control_init(void)" \
        "positive module init function missing"
    source_has "$POSITIVE_SOURCE" \
        "module_init(expose_stock_kmi_unsigned_control_init)" \
        "positive module init registration missing"
    source_has "$POSITIVE_SOURCE" \
        "return 0;" \
        "positive module must admit insertion from its init function"
    source_has "$POSITIVE_SOURCE" \
        'MODULE_LICENSE("GPL")' \
        "positive module is not GPL-licensed"
    source_has "$POSITIVE_SOURCE" \
        "@ref LLP 0137#stock-kmi-kernel-module-contract" \
        "positive module LLP reference missing"
    if grep -Eq '(^|[^[:alnum:]_])EXPORT_SYMBOL(_GPL|_NS|_NS_GPL)?[[:space:]]*[(]' \
            "$POSITIVE_SOURCE"; then
        die "positive module must not export any symbol"
    fi
    source_has "$NEGATIVE_SOURCE" \
        "EXPORT_SYMBOL_GPL(rfkill_alloc)" \
        "negative module does not export the evidence-pinned protected symbol"
    source_has "$NEGATIVE_SOURCE" \
        "struct rfkill *rfkill_alloc(const char *name," \
        "negative module must define rfkill_alloc with its kernel prototype"
    source_has "$NEGATIVE_SOURCE" \
        "#include <linux/rfkill.h>" \
        "negative module must use the exact kernel rfkill declaration"
    source_has "$NEGATIVE_SOURCE" \
        "module_init(expose_stock_kmi_protected_export_init)" \
        "negative module init registration missing"
    source_has "$NEGATIVE_SOURCE" \
        "@ref LLP 0137#stock-kmi-kernel-module-contract" \
        "negative module LLP reference missing"
    source_has "$NEGATIVE_SOURCE" \
        'MODULE_LICENSE("GPL")' \
        "negative module is not GPL-licensed"
    source_has "$KBUILD_FILE" \
        "ifeq (\$(EXPOSE_STOCK_KMI_SIGNATURE_FIXTURES),1)" \
        "signature fixtures are not explicitly gated in the shared Kbuild"
    source_has "$KBUILD_FILE" \
        "obj-m += expose_stock_kmi_unsigned_control.o" \
        "positive module missing from fixture Kbuild"
    source_has "$KBUILD_FILE" \
        "obj-m += expose_stock_kmi_protected_export.o" \
        "negative module missing from fixture Kbuild"
    source_has "$SIG_TRACE_PATCH" \
        "__entry->sig_ok = module_sig_ok(mod);" \
        "production trace patch does not record module_sig_ok"
    source_has "$SIG_TRACE_PATCH" \
        'sig_ok=%d' \
        "production trace patch does not print the sig_ok class"
}

build_modules() {
    local kernel_build="${EXPOSE_STOCK_KMI_KERNEL_BUILD:-}"
    local module_root="$fixture_tmp/modules"
    local protected_exports_header="$kernel_build/include/generated/gki_module_protected_exports.h"
    local unprotected_symbols_header="$kernel_build/include/generated/gki_module_unprotected.h"
    local module

    [ -n "$kernel_build" ] ||
        die "EXPOSE_STOCK_KMI_KERNEL_BUILD is required for $mode"
    [ -f "$kernel_build/Makefile" ] ||
        die "kernel build Makefile is missing"
    [ -f "$kernel_build/.config" ] ||
        die "kernel build .config is missing"
    command -v make >/dev/null 2>&1 || die "make is required"
    config_has "$kernel_build/.config" \
        "CONFIG_MODULES=y" \
        "kernel build does not enable loadable modules"
    config_has "$kernel_build/.config" \
        "CONFIG_MODULE_SIG_PROTECT=y" \
        "kernel build does not preserve Android GKI module protection"
    config_has "$kernel_build/.config" \
        "CONFIG_MODULE_SIG=y" \
        "kernel build does not enable module signature classification"
    if grep -Eq '^CONFIG_MODULE_SIG_FORCE=y$' "$kernel_build/.config"; then
        die "kernel build forces signatures, so the unsigned positive control cannot load"
    fi
    config_has "$kernel_build/.config" \
        "CONFIG_RFKILL=m" \
        "rfkill must be modular so rfkill_alloc is not a built-in duplicate"
    if [ "$mode" = "qemu" ]; then
        config_has "$kernel_build/.config" \
            "CONFIG_TRACEPOINTS=y" \
            "QEMU kernel does not enable tracepoints"
        config_has "$kernel_build/.config" \
            "CONFIG_EVENT_TRACING=y" \
            "QEMU kernel does not enable event tracing"
        config_has "$kernel_build/.config" \
            "CONFIG_TRACING=y" \
            "QEMU kernel does not expose tracefs"
        config_has "$kernel_build/.config" \
            "CONFIG_PROC_FS=y" \
            "QEMU kernel does not provide procfs"
        config_has "$kernel_build/.config" \
            "CONFIG_SYSFS=y" \
            "QEMU kernel does not provide sysfs"
        config_has "$kernel_build/.config" \
            "CONFIG_DEVTMPFS=y" \
            "QEMU kernel does not provide devtmpfs"
    fi

    [ -f "$protected_exports_header" ] ||
        die "generated protected-export header is missing; prepare the exact kernel build first"
    [ -f "$unprotected_symbols_header" ] ||
        die "generated unprotected-symbol header is missing; prepare the exact kernel build first"
    grep -Eq '^[[:space:]]*"[^"]+",[[:space:]]*$' \
        "$unprotected_symbols_header" ||
        die "kernel build has no active GKI unprotected-symbol policy"
    grep -Eq '^[[:space:]]*"rfkill_alloc",[[:space:]]*$' \
        "$protected_exports_header" ||
        die "rfkill_alloc is absent from the exact generated protected-export list"

    mkdir -p "$module_root"
    cp "$FIXTURE_DIR"/*.c "$KBUILD_FILE" "$module_root/"
    make -s -C "$kernel_build" \
        M="$module_root" \
        EXPOSE_STOCK_KMI_SIGNATURE_FIXTURES=1 \
        modules
    [ -f "$module_root/expose_stock_kmi_unsigned_control.ko" ] ||
        die "positive module was not built"
    [ -f "$module_root/expose_stock_kmi_protected_export.ko" ] ||
        die "negative module was not built"
    [ ! -e "$module_root/expose_stock_kmi_autoload_trigger.ko" ] ||
        die "shared Kbuild selected the autoload fixtures in signature mode"
    [ ! -e "$module_root/expose_stock_kmi_autoload_target.ko" ] ||
        die "shared Kbuild selected the autoload fixtures in signature mode"
    [ -f "$module_root/Module.symvers" ] ||
        die "external-module build did not produce Module.symvers"
    if [ "$(
            awk -F '\t' '
                $2 == "rfkill_alloc" &&
                $3 ~ /(^|\\/)expose_stock_kmi_protected_export$/ &&
                $4 == "EXPORT_SYMBOL_GPL" {
                    count++
                }
                END { print count + 0 }
            ' "$module_root/Module.symvers"
        )" -ne 1 ]; then
        die "negative module does not have exactly one rfkill_alloc export"
    fi
    if [ "$(
            awk -F '\t' '
                $3 ~ /(^|\\/)expose_stock_kmi_protected_export$/ {
                    count++
                }
                END { print count + 0 }
            ' "$module_root/Module.symvers"
        )" -ne 1 ]; then
        die "negative module must export only rfkill_alloc"
    fi
    if awk -F '\t' '
            $3 ~ /(^|\/)expose_stock_kmi_unsigned_control$/ {
                found = 1
            }
            END { exit found ? 0 : 1 }
        ' "$module_root/Module.symvers"; then
        die "positive module unexpectedly exports a symbol"
    fi
    for module in \
        "$module_root/expose_stock_kmi_unsigned_control.ko" \
        "$module_root/expose_stock_kmi_protected_export.ko"; do
        if grep -aFq '~Module signature appended~' "$module"; then
            die "fixture unexpectedly carries a module signature: ${module##*/}"
        fi
    done
}

write_guest() {
    local guest_root="$1"

    mkdir -p "$guest_root/bin" "$guest_root/dev" "$guest_root/fixtures" \
        "$guest_root/proc" "$guest_root/sbin" "$guest_root/sys"
    cp "$EXPOSE_STOCK_KMI_BUSYBOX" "$guest_root/bin/busybox"
    chmod 0755 "$guest_root/bin/busybox"
    ln -s ../bin/busybox "$guest_root/bin/sh"
    ln -s ../bin/busybox "$guest_root/bin/mount"
    ln -s ../bin/busybox "$guest_root/bin/insmod"
    ln -s ../bin/busybox "$guest_root/sbin/poweroff"

    # This script exists only inside the disposable initramfs.
    cat >"$guest_root/init" <<'GUEST_INIT'
#!/bin/sh
/bin/mount -t proc proc /proc
/bin/mount -t sysfs sysfs /sys
/bin/mount -t devtmpfs devtmpfs /dev
/bin/mount -t tracefs tracefs /sys/kernel/tracing
exec </dev/console >/dev/console 2>&1

trace_instance=/sys/kernel/tracing/instances/expose-stock-kmi-signature
/bin/busybox mkdir "$trace_instance"
printf '0\n' >"$trace_instance/tracing_on"
printf '\n' >"$trace_instance/trace"
printf '1\n' >"$trace_instance/events/module/module_load/enable"
printf '1\n' >"$trace_instance/tracing_on"
trace_enable="$(/bin/busybox cat "$trace_instance/events/module/module_load/enable" 2>/dev/null)"
trace_on="$(/bin/busybox cat "$trace_instance/tracing_on" 2>/dev/null)"

preexisting_rfkill=0
/bin/busybox grep -q '^rfkill ' /proc/modules && preexisting_rfkill=1

/bin/insmod /fixtures/expose_stock_kmi_unsigned_control.ko
positive_status=$?
/bin/insmod /fixtures/expose_stock_kmi_protected_export.ko
negative_status=$?

positive_loaded=0
negative_loaded=0
/bin/busybox grep -q '^expose_stock_kmi_unsigned_control ' /proc/modules &&
    positive_loaded=1
/bin/busybox grep -q '^expose_stock_kmi_protected_export ' /proc/modules &&
    negative_loaded=1
positive_sig_ok_count="$(
    /bin/busybox grep -c \
        'module_load: expose_stock_kmi_unsigned_control .*sig_ok=0' \
        "$trace_instance/trace" 2>/dev/null
)"
positive_wrong_sig_count="$(
    /bin/busybox grep -c \
        'module_load: expose_stock_kmi_unsigned_control .*sig_ok=1' \
        "$trace_instance/trace" 2>/dev/null
)"
negative_load_count="$(
    /bin/busybox grep -c \
        'module_load: expose_stock_kmi_protected_export ' \
        "$trace_instance/trace" 2>/dev/null
)"
denial_seen=0
/bin/busybox dmesg |
    /bin/busybox grep -Fq 'exports protected symbol rfkill_alloc' &&
    denial_seen=1
duplicate_seen=0
/bin/busybox dmesg |
    /bin/busybox grep -Fq 'exports duplicate symbol rfkill_alloc' &&
    duplicate_seen=1

verdict=FAIL
if [ "$preexisting_rfkill" -eq 0 ] &&
        [ "$trace_enable" = "1" ] &&
        [ "$trace_on" = "1" ] &&
        [ "$positive_status" -eq 0 ] &&
        [ "$positive_loaded" -eq 1 ] &&
        [ "$positive_sig_ok_count" -ge 1 ] &&
        [ "$positive_wrong_sig_count" -eq 0 ] &&
        [ "$negative_status" -ne 0 ] &&
        [ "$negative_loaded" -eq 0 ] &&
        [ "$negative_load_count" -eq 0 ] &&
        [ "$denial_seen" -eq 1 ] &&
        [ "$duplicate_seen" -eq 0 ]; then
    verdict=PASS
fi
echo "EXPOSE_STOCK_KMI_SIG_RESULT verdict=$verdict preexisting_rfkill=$preexisting_rfkill trace_enable=$trace_enable trace_on=$trace_on positive_status=$positive_status positive_loaded=$positive_loaded positive_sig_ok_count=$positive_sig_ok_count positive_wrong_sig_count=$positive_wrong_sig_count negative_status=$negative_status negative_loaded=$negative_loaded negative_load_count=$negative_load_count denial_seen=$denial_seen duplicate_seen=$duplicate_seen"
/sbin/poweroff -f
while :; do :; done
GUEST_INIT
    chmod 0755 "$guest_root/init"
}

run_qemu() {
    local guest_root="$fixture_tmp/guest"
    local initramfs="$fixture_tmp/initramfs.cpio.gz"
    local qemu_log="$fixture_tmp/qemu.log"
    local qemu_bin="${EXPOSE_STOCK_KMI_QEMU_BIN:-qemu-system-x86_64}"
    local timeout_bin="${EXPOSE_STOCK_KMI_TIMEOUT_BIN:-timeout}"
    local timeout_seconds="${EXPOSE_STOCK_KMI_QEMU_TIMEOUT_SECONDS:-60}"
    local rc

    : "${EXPOSE_STOCK_KMI_KERNEL_IMAGE:?EXPOSE_STOCK_KMI_KERNEL_IMAGE is required}"
    : "${EXPOSE_STOCK_KMI_BUSYBOX:?EXPOSE_STOCK_KMI_BUSYBOX is required}"
    [ -f "$EXPOSE_STOCK_KMI_KERNEL_IMAGE" ] || die "kernel image is missing"
    [ -x "$EXPOSE_STOCK_KMI_BUSYBOX" ] || die "static BusyBox is not executable"
    command -v "$qemu_bin" >/dev/null 2>&1 || die "QEMU binary is missing"
    command -v "$timeout_bin" >/dev/null 2>&1 || die "timeout is missing"
    command -v cpio >/dev/null 2>&1 || die "cpio is missing"
    command -v gzip >/dev/null 2>&1 || die "gzip is missing"
    command -v file >/dev/null 2>&1 || die "file is missing"
    file "$EXPOSE_STOCK_KMI_BUSYBOX" | grep -qi "statically linked" ||
        die "EXPOSE_STOCK_KMI_BUSYBOX must be statically linked"

    write_guest "$guest_root"
    cp \
        "$fixture_tmp/modules/expose_stock_kmi_unsigned_control.ko" \
        "$fixture_tmp/modules/expose_stock_kmi_protected_export.ko" \
        "$guest_root/fixtures/"
    (
        cd "$guest_root"
        find . -print0 |
            cpio --null -o --format=newc --owner=0:0 2>/dev/null
    ) | gzip -n >"$initramfs"

    set +e
    "$timeout_bin" "$timeout_seconds" "$qemu_bin" \
        -machine accel=tcg -cpu max -m 256M -smp 1 \
        -kernel "$EXPOSE_STOCK_KMI_KERNEL_IMAGE" \
        -initrd "$initramfs" \
        -append "console=ttyS0 rdinit=/init panic=-1" \
        -nographic -no-reboot >"$qemu_log" 2>&1
    rc=$?
    set -e
    [ "$rc" -ne 124 ] || die "QEMU timed out after ${timeout_seconds}s"
    if ! grep -Fq "EXPOSE_STOCK_KMI_SIG_RESULT verdict=PASS" "$qemu_log"; then
        tail -40 "$qemu_log" >&2
        die "QEMU did not prove protected-export denial (rc=$rc)"
    fi
}

case "${1:-}" in
    "") ;;
    --static) mode=static ;;
    --build) mode=build ;;
    --qemu) mode=qemu ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; die "unknown argument: $1" ;;
esac
[ "$#" -le 1 ] || die "only one mode argument is accepted"

static_check
if [ "$mode" = "static" ]; then
    echo "PASS stock-kmi-signature-policy-fixture static-only"
    exit 0
fi

fixture_tmp="$(mktemp -d "${TMPDIR:-/tmp}/expose-stock-kmi-sig.XXXXXX")"
build_modules
if [ "$mode" = "qemu" ]; then
    run_qemu
    echo "PASS stock-kmi-signature-policy-fixture qemu"
else
    echo "PASS stock-kmi-signature-policy-fixture build-only"
fi
