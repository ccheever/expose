#!/usr/bin/env bash
# Host/static checks for the independent pre-UFS emergency-record substrate.
# @ref LLP 0137#stock-kmi-kernel-module-contract — verify that the second sink
# is built in, proof-bound, bounded, readable, and never assigned a repo-default
# physical address before exact-device qualification.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || {
    cd "$SCRIPT_DIR/.."
    pwd
})"
DRIVER="$REPO_ROOT/scripts/kernel-patches/nothing-phone-stock-kmi-emergency-record.c"
PATCH="$REPO_ROOT/scripts/kernel-patches/nothing-phone-stock-kmi-emergency-record.patch"
SOURCE_BUILDER="$REPO_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh"
INITRAMFS_BUILDER="$REPO_ROOT/scripts/build-nothing-phone-builtin-initramfs-boot-probe.sh"
READER_BUILDER="$REPO_ROOT/scripts/build-stock-kmi-emergency-record-recovery-reader.sh"
BOOT_WRAPPER="$REPO_ROOT/scripts/run-stock-kmi-recovery-reader-temporary-boot.sh"
COLLECTOR="$REPO_ROOT/scripts/collect-stock-kmi-emergency-record.sh"
FORMAT_DIR="$REPO_ROOT/tools/stock-kmi-emergency-record"
READER_SOURCE="$FORMAT_DIR/expose_emergency_record_reader.c"

for required_file in \
    "$DRIVER" \
    "$PATCH" \
    "$SOURCE_BUILDER" \
    "$INITRAMFS_BUILDER" \
    "$READER_BUILDER" \
    "$BOOT_WRAPPER" \
    "$COLLECTOR" \
    "$READER_SOURCE" \
    "$FORMAT_DIR/stock_kmi_emergency_record.py" \
    "$FORMAT_DIR/test_stock_kmi_emergency_record.py" \
    "$FORMAT_DIR/test_expose_emergency_record_reader.py"; do
    test -f "$required_file"
done

bash -n "$SOURCE_BUILDER"
bash -n "$INITRAMFS_BUILDER"
bash -n "$READER_BUILDER"
bash -n "$BOOT_WRAPPER"
bash -n "$COLLECTOR"
git apply --numstat "$PATCH" >/dev/null

grep -Fq 'bool "Expose reserved-memory emergency evidence record"' "$PATCH"
grep -Fq 'obj-$(CONFIG_EXPOSE_EMERGENCY_RECORD) += expose_emergency_record.o' "$PATCH"
grep -Fq 'early_param("expose_emergency_record"' "$DRIVER"
grep -Fq 'memblock_is_region_reserved' "$DRIVER"
grep -Fq 'memblock_reserve' "$DRIVER"
grep -Fq 'memblock_mark_nomap' "$DRIVER"
grep -Fq 'subsys_initcall(expose_emergency_record_init)' "$DRIVER"
grep -Fq 'device_create_with_groups' "$DRIVER"
grep -Fq '.fsync = expose_fsync' "$DRIVER"
grep -Fq 'EXPOSE_RECORD_CORRUPT' "$DRIVER"
grep -Fq 'result = -ENOSPC' "$DRIVER"
grep -Fq 'exposes only integrity-checked records' "$DRIVER"
if grep -Fq 'module_init(' "$DRIVER"; then
    echo "ERROR: emergency-record driver gained a module init path" >&2
    exit 1
fi
if grep -Eiq 'affbff000|ramoops\.mem_address|PHYS_ADDR.*default 0x[1-9a-f]' \
        "$DRIVER" "$PATCH"; then
    echo "ERROR: emergency-record source contains a device physical-address default" >&2
    exit 1
fi

grep -Fq 'stock_kmi_emergency_record_driver_sha256=' "$SOURCE_BUILDER"
grep -Fq 'stock_kmi_emergency_record_patch_sha256=' "$SOURCE_BUILDER"
grep -Fq 'physical range/device/driver tuple differs' "$SOURCE_BUILDER"
grep -Fq -- '--enable EXPOSE_EMERGENCY_RECORD' "$SOURCE_BUILDER"
grep -Fq 'CONFIG_EXPOSE_EMERGENCY_RECORD_PROVISIONING_SHA256' "$SOURCE_BUILDER"
grep -Fq 'expose_emergency_record=$STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR' \
    "$SOURCE_BUILDER"
grep -Fq 'STOCK_KMI_EMERGENCY_RECORD_PHYS_ADDR=' "$INITRAMFS_BUILDER"
grep -Fq 'STOCK_KMI_EMERGENCY_RECORD_REGION_SIZE=' "$INITRAMFS_BUILDER"
grep -Fq 'stock-kmi-recovery-reader-runtime-v1' "$READER_BUILDER"
grep -Fq 'reader_source digest differs from repository source' "$READER_BUILDER"
grep -Fq -- '--expected-wrapper-sha256' "$BOOT_WRAPPER"
grep -Fq -- '--expected-authorization-capsule-sha256' "$BOOT_WRAPPER"
grep -Fq '"$SNAPSHOT_FASTBOOT" -s "$SERIAL" getvar product' "$BOOT_WRAPPER"
grep -Fq '"$SNAPSHOT_FASTBOOT" -s "$SERIAL" getvar current-slot' "$BOOT_WRAPPER"
grep -Fq '"$SNAPSHOT_FASTBOOT" -s "$SERIAL" boot "$SNAPSHOT_IMAGE"' "$BOOT_WRAPPER"
grep -Fq '[sys.argv[1], "-L", sys.argv[2], "nodaemon", "server"]' \
    "$BOOT_WRAPPER"
grep -Fq -- '-H "$ADB_SERVER_HOST"' "$BOOT_WRAPPER"
grep -Fq -- '-P "$ADB_SERVER_PORT"' "$BOOT_WRAPPER"
grep -Fq 'kill-server' "$BOOT_WRAPPER"
grep -Fq 'transport_environment=explicit_minimal_private_home' "$BOOT_WRAPPER"
grep -Fq 'EXPOSE_RECOVERY_RUNTIME_IDENTITY_SHA256' "$READER_SOURCE"
grep -Fq 'open(EXPOSE_OPEN_DEVICE_PATH, O_RDONLY | O_CLOEXEC | O_NOFOLLOW)' \
    "$READER_SOURCE"
grep -Fq 'fstat(fd, &status)' "$READER_SOURCE"
grep -Fq 'S_ISCHR(status.st_mode)' "$READER_SOURCE"
grep -Fq 'major(status.st_rdev)' "$READER_SOURCE"
grep -Fq 'minor(status.st_rdev)' "$READER_SOURCE"
grep -Fq 'adb_cmd=(' "$COLLECTOR"
grep -Fq -- '-H "$ADB_SERVER_HOST"' "$COLLECTOR"
grep -Fq -- '-P "$ADB_SERVER_PORT"' "$COLLECTOR"
grep -Fq '[sys.argv[1], "-L", sys.argv[2], "nodaemon", "server"]' \
    "$COLLECTOR"
grep -Fq 'kill-server' "$COLLECTOR"
grep -Fq -- '--expected-current-slot' "$COLLECTOR"
grep -Fq -- '--expected-recovery-runtime-identity-sha256' "$COLLECTOR"
grep -Fq -- '--expected-reader-helper-sha256' "$COLLECTOR"
grep -Fq -- '--recovery-runtime-manifest' "$COLLECTOR"
grep -Fq -- '--recovery-boot-transcript' "$COLLECTOR"
grep -Fq -- '--expected-recovery-boot-transcript-sha256' "$COLLECTOR"
grep -Fq -- '--expected-recovery-boot-wrapper-sha256' "$COLLECTOR"
grep -Fq -- '--expected-authorization-capsule-sha256' "$COLLECTOR"
grep -Fq -- '--expected-adb-sha256' "$COLLECTOR"
grep -Fq -- '--expected-fastboot-sha256' "$COLLECTOR"
grep -Fq -- '--expected-collector-sha256' "$COLLECTOR"
grep -Fq -- '--expected-parser-sha256' "$COLLECTOR"
grep -Fq 'RECOVERY_RUNTIME_IDENTITY_PATH="/etc/expose-recovery-reader.identity"' \
    "$COLLECTOR"
grep -Fq 'RECOVERY_RUNTIME_MANIFEST_PATH="/etc/expose-recovery-reader.runtime-manifest"' \
    "$COLLECTOR"
grep -Fq 'READER_HELPER="/expose-emergency-record-reader"' "$COLLECTOR"
grep -Fq "exec-out stat -c '%t:%T'" "$COLLECTOR"
grep -Fq -- '--device "$DEVICE_PATH"' "$COLLECTOR"
grep -Fq -- '--size "$EXPECTED_REGION_SIZE_DECIMAL"' "$COLLECTOR"
grep -Fq 'reader-helper-read.status.txt' "$COLLECTOR"
if grep -Fq 'exec-out cat "$DEVICE_PATH"' "$COLLECTOR"; then
    echo "ERROR: collector bypasses the reviewed same-fd reader helper" >&2
    exit 1
fi
grep -Fq -- '--expected-nonce' "$COLLECTOR"
grep -Fq -- '--expected-primary-failure-code' "$COLLECTOR"
grep -Fq -- '--expected-recovery-image-sha256' "$COLLECTOR"
grep -Fq -- '--expected-sysfs-identity-sha256' "$COLLECTOR"
grep -Fq 'cat /proc/modules' "$COLLECTOR"
grep -Fq 'cat /proc/sys/kernel/modprobe' "$COLLECTOR"
grep -Fq 'cat /proc/sys/kernel/modules_disabled' "$COLLECTOR"
grep -Fq -- '--expected-event "$EXPECTED_EVENT"' "$COLLECTOR"
grep -Fq 'strict transaction matcher result is missing' "$COLLECTOR"

python3 - "$DRIVER" "$FORMAT_DIR/stock_kmi_emergency_record.py" <<'PY'
import pathlib
import re
import sys

driver = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
parser = pathlib.Path(sys.argv[2]).read_text(encoding="utf-8")

def c_number(name):
    match = re.search(rf"^#define {name} ([0-9]+)U?$", driver, re.MULTILINE)
    if match is None:
        raise SystemExit(f"missing numeric driver constant {name}")
    return int(match.group(1))

if c_number("EXPOSE_SLOT_SIZE") != 1024:
    raise SystemExit("driver slot size drift")
if c_number("EXPOSE_MAX_PAYLOAD") != 512:
    raise SystemExit("driver payload bound drift")
if 'MAGIC = b"EXSKMI1\\x00"' not in parser:
    raise SystemExit("parser magic drift")
if 'COMMIT = b"COMMIT1\\x00"' not in parser:
    raise SystemExit("parser commit magic drift")
if "u8 padding[432];" not in driver:
    raise SystemExit("driver canonical record geometry drift")
PY

fixture_root="$(mktemp -d "${TMPDIR:-/tmp}/stock-kmi-emergency-collector.XXXXXX")"
trap 'rm -rf -- "$fixture_root"' EXIT
mkdir -p "$fixture_root/bin"
fake_adb="$fixture_root/bin/adb"
cat >"$fake_adb" <<'SH'
#!/bin/bash
set -euo pipefail

CONTROL_ROOT=@@CONTROL_ROOT@@

control_path() {
    printf '%s/%s' "$CONTROL_ROOT" "$1"
}

control_value() {
    /bin/cat -- "$(control_path "$1")"
}

require_minimal_environment() {
    local expected_socket="$1"
    local variable=""
    if [ "${LANG:-}" != "C" ] || [ "${LC_ALL:-}" != "C" ] ||
            [ ! -d "${HOME:-}" ] || [ ! -d "${TMPDIR:-}" ] ||
            [ "${ADB_SERVER_SOCKET:-}" != "$expected_socket" ]; then
        echo "fake adb received a noncanonical transport environment" >&2
        exit 89
    fi
    for variable in \
        ADB_VENDOR_KEYS \
        ANDROID_ADB_SERVER_PORT \
        LD_PRELOAD \
        LD_LIBRARY_PATH \
        DYLD_INSERT_LIBRARIES \
        DYLD_LIBRARY_PATH; do
        if [ -n "${!variable+x}" ]; then
            echo "fake adb inherited poisoned ambient variable: $variable" >&2
            exit 89
        fi
    done
}

emit_observation() {
    local key="$1"
    local default_file="$2"
    local before_file=""
    local after_file=""
    local value_file="$default_file"
    local count=0
    local count_file=""
    local state_dir=""
    before_file="$(control_path "${key}_BEFORE")"
    after_file="$(control_path "${key}_AFTER")"
    if [ -f "$(control_path STATE_DIR)" ]; then
        state_dir="$(control_value STATE_DIR)"
    fi
    if [ -n "$state_dir" ]; then
        /bin/mkdir -p -- "$state_dir"
        count_file="$state_dir/$key.count"
        if [ -f "$count_file" ]; then
            count="$(/bin/cat -- "$count_file")"
        fi
        printf '%s\n' "$((count + 1))" >"$count_file"
    fi
    if [ "$count" -eq 0 ] && [ -f "$before_file" ]; then
        value_file="$before_file"
    elif [ "$count" -gt 0 ] && [ -f "$after_file" ]; then
        value_file="$after_file"
    elif [ -f "$before_file" ]; then
        value_file="$before_file"
    fi
    /bin/cat -- "$value_file"
}

if [ "${1:-}" = "-L" ]; then
    if [ "$#" -ne 4 ] || [ "$3" != "nodaemon" ] || [ "$4" != "server" ] ||
            ! printf '%s\n' "$2" |
                /usr/bin/grep -Eq '^tcp:127\.0\.0\.1:[1-9][0-9]{3,4}$' ||
            [ "${2##*:}" = "5037" ]; then
        echo "fake adb rejected non-private server startup" >&2
        exit 90
    fi
    require_minimal_environment "$2"
    server_port="${2##*:}"
    active_file="$(control_path "server-$server_port.active")"
    [ ! -e "$active_file" ] || {
        echo "fake adb private endpoint is already active" >&2
        exit 90
    }
    printf '%s\n' "$2" >"$active_file"
    printf 'start endpoint=%s\n' "$2" >>"$(control_path INVOCATIONS)"
    trap '/bin/rm -f -- "$active_file"; exit 143' TERM INT HUP
    while [ -f "$active_file" ]; do
        /bin/sleep 0.01
    done
    exit 0
fi

if [ "${1:-}" != "-H" ] || [ "${2:-}" != "127.0.0.1" ] ||
        [ "${3:-}" != "-P" ] ||
        ! printf '%s\n' "${4:-}" |
            /usr/bin/grep -Eq '^[1-9][0-9]{3,4}$' ||
        [ "${4:-}" = "5037" ]; then
    echo "fake adb requires an explicit non-ambient -H/-P endpoint" >&2
    exit 90
fi
server_port="$4"
server_endpoint="tcp:127.0.0.1:$server_port"
require_minimal_environment "$server_endpoint"
active_file="$(control_path "server-$server_port.active")"
[ -f "$active_file" ] || {
    echo "fake adb client did not find its private server" >&2
    exit 90
}
shift 4

if [ "${1:-}" = "kill-server" ]; then
    [ "$#" -eq 1 ] || exit 90
    printf 'kill endpoint=%s\n' "$server_endpoint" \
        >>"$(control_path INVOCATIONS)"
    /bin/rm -f -- "$active_file"
    exit 0
fi
if [ "${1:-}" != "-s" ] || [ "$#" -lt 3 ] ||
        [ "$2" != "$(control_value EXPECTED_SERIAL)" ]; then
    echo "fake adb requires exact private-server -s SERIAL" >&2
    exit 90
fi
shift 2
printf 'client endpoint=%s operation=%s\n' "$server_endpoint" "$1" \
    >>"$(control_path INVOCATIONS)"

case "$1" in
    get-state)
        printf 'device\n'
        ;;
    exec-out)
        shift
        case "${1:-}" in
            cat)
                case "${2:-}" in
                    /etc/expose-recovery-reader.identity)
                        control_value RUNTIME_IDENTITY
                        printf '\n'
                        ;;
                    /etc/expose-recovery-reader.runtime-manifest)
                        /bin/cat -- "$(control_value RUNTIME_MANIFEST_PATH)"
                        ;;
                    /expose-emergency-record-reader)
                        /bin/cat -- "$(control_value HELPER_PATH)"
                        ;;
                    /proc/sys/kernel/random/boot_id)
                        emit_observation BOOT_ID "$(control_path BOOT_ID)"
                        ;;
                    /proc/modules)
                        emit_observation PROC_MODULES "$(control_path PROC_MODULES)"
                        ;;
                    /proc/sys/kernel/modprobe)
                        emit_observation MODPROBE "$(control_path MODPROBE)"
                        ;;
                    /proc/sys/kernel/modules_disabled)
                        emit_observation MODULES_DISABLED \
                            "$(control_path MODULES_DISABLED)"
                        ;;
                    /sys/dev/char/241:0/*)
                        attribute="${2##*/}"
                        /bin/cat -- \
                            "$(control_value SYSFS_DIR)/$attribute.txt"
                        ;;
                    *)
                        echo "unsupported fake exec-out cat path: ${2:-}" >&2
                        exit 91
                        ;;
                esac
                ;;
            /expose-emergency-record-reader)
                case "${2:-}" in
                    --identity)
                        if [ "$#" -ne 2 ]; then
                            echo "unexpected reader-helper identity request" >&2
                            exit 92
                        fi
                        control_value HELPER_IDENTITY
                        printf '\n'
                        ;;
                    --device)
                        if [ "$#" -ne 9 ] ||
                                [ "${3:-}" != "/dev/expose-emergency-record" ] ||
                                [ "${4:-}" != "--major" ] ||
                                [ "${5:-}" != "241" ] ||
                                [ "${6:-}" != "--minor" ] ||
                                [ "${7:-}" != "0" ] ||
                                [ "${8:-}" != "--size" ] ||
                                [ "${9:-}" != "65536" ]; then
                            echo "unexpected reader-helper device request" >&2
                            exit 92
                        fi
                        /bin/cat -- "$(control_value RAW_REGION_PATH)"
                        ;;
                    *)
                        echo "unexpected reader-helper request" >&2
                        exit 92
                        ;;
                esac
                ;;
            stat)
                if [ "${2:-}" != "-c" ] || [ "${3:-}" != "%t:%T" ] ||
                        [ "${4:-}" != "/dev/expose-emergency-record" ]; then
                    echo "unexpected stat request" >&2
                    exit 93
                fi
                control_value RDEV
                printf '\n'
                ;;
            *)
                echo "unsupported fake exec-out request: ${1:-}" >&2
                exit 94
                ;;
        esac
        ;;
    shell)
        shift
        case "${1:-}" in
            uname)
                printf 'Linux fake-recovery 6.6.92 aarch64\n'
                ;;
            cat)
                case "${2:-}" in
                    /proc/cmdline)
                        control_value CMDLINE
                        printf '\n'
                        ;;
                    /proc/modules)
                        emit_observation PROC_MODULES "$(control_path PROC_MODULES)"
                        ;;
                    /proc/sys/kernel/modprobe)
                        emit_observation MODPROBE "$(control_path MODPROBE)"
                        ;;
                    /proc/sys/kernel/modules_disabled)
                        emit_observation MODULES_DISABLED \
                            "$(control_path MODULES_DISABLED)"
                        ;;
                    /sys/dev/char/241:0/*)
                        attribute="${2##*/}"
                        /bin/cat -- \
                            "$(control_value SYSFS_DIR)/$attribute.txt"
                        ;;
                    *)
                        echo "unsupported fake shell cat path: ${2:-}" >&2
                        exit 95
                        ;;
                esac
                ;;
            ls)
                printf 'crw------- 1 root root 241, 0 fake-device\n'
                ;;
            readlink)
                if [ "${2:-}" != "/sys/dev/char/241:0" ]; then
                    echo "unexpected fake readlink request" >&2
                    exit 96
                fi
                /bin/cat -- "$(control_value SYSFS_DIR)/link.txt"
                ;;
            *)
                echo "unsupported fake shell request: ${1:-}" >&2
                exit 96
                ;;
        esac
        ;;
    *)
        echo "unsupported fake adb operation: $1" >&2
        exit 97
        ;;
esac
SH
chmod 0755 "$fake_adb"

fake_fastboot="$fixture_root/bin/fastboot"
cat >"$fake_fastboot" <<'SH'
#!/bin/bash
set -euo pipefail

CONTROL_ROOT=@@CONTROL_ROOT@@

control_value() {
    /bin/cat -- "$CONTROL_ROOT/$1"
}

for variable in \
    ADB_SERVER_SOCKET \
    ADB_VENDOR_KEYS \
    ANDROID_ADB_SERVER_PORT \
    LD_PRELOAD \
    LD_LIBRARY_PATH \
    DYLD_INSERT_LIBRARIES \
    DYLD_LIBRARY_PATH; do
    if [ -n "${!variable+x}" ]; then
        echo "fake fastboot inherited poisoned ambient variable: $variable" >&2
        exit 98
    fi
done
if [ "${LANG:-}" != "C" ] || [ "${LC_ALL:-}" != "C" ] ||
        [ ! -d "${HOME:-}" ] || [ ! -d "${TMPDIR:-}" ]; then
    echo "fake fastboot received a noncanonical transport environment" >&2
    exit 98
fi
if [ "${1:-}" != "-s" ] || [ "$#" -lt 4 ] ||
        [ "$2" != "$(control_value EXPECTED_SERIAL)" ]; then
    echo "fake fastboot requires the exact -s SERIAL operation" >&2
    exit 98
fi
case "$3" in
    getvar)
        case "${4:-}" in
            product)
                [ "$#" -eq 4 ] || exit 98
                printf 'getvar:product\n' >>"$CONTROL_ROOT/FASTBOOT_LOG"
                printf 'product: %s\nfinished. total time: 0.001s\n' \
                    "$(control_value FASTBOOT_PRODUCT)" >&2
                ;;
            current-slot)
                [ "$#" -eq 4 ] || exit 98
                printf 'getvar:current-slot\n' >>"$CONTROL_ROOT/FASTBOOT_LOG"
                printf 'current-slot: %s\nfinished. total time: 0.001s\n' \
                    "$(control_value FASTBOOT_CURRENT_SLOT)" >&2
                ;;
            *)
                echo "unexpected fake fastboot getvar request" >&2
                exit 98
                ;;
        esac
        ;;
    boot)
        if [ "$#" -ne 4 ] || [ ! -f "$4" ]; then
            echo "unexpected fake fastboot boot artifact" >&2
            exit 98
        fi
        printf 'boot\n' >>"$CONTROL_ROOT/FASTBOOT_LOG"
        printf 'booting reviewed fixture\n'
        printf 'finished. total time: 0.001s\n' >&2
        ;;
    *)
        echo "unsupported fake fastboot operation: $3" >&2
        exit 98
        ;;
esac
SH
chmod 0755 "$fake_fastboot"

fake_transport_control="$fixture_root/fake-transport-control"
mkdir -p "$fake_transport_control"
python3 - \
    "$fake_adb" \
    "$fake_fastboot" \
    "$fake_transport_control" <<'PY'
import pathlib
import shlex
import sys

replacement = f"CONTROL_ROOT={shlex.quote(sys.argv[3])}"
for value in sys.argv[1:3]:
    path = pathlib.Path(value)
    text = path.read_text(encoding="utf-8")
    if text.count("CONTROL_ROOT=@@CONTROL_ROOT@@") != 1:
        raise SystemExit("fake transport control placeholder drift")
    path.write_text(
        text.replace("CONTROL_ROOT=@@CONTROL_ROOT@@", replacement),
        encoding="utf-8",
    )
PY

runtime_manifest="$fixture_root/runtime-components.manifest"
fixture_component_digest="$(printf '55%.0s' {1..32})"
printf '%s\n' \
    "stock-kmi-recovery-reader-runtime-v1" \
    "component adb_transport_config $fixture_component_digest" \
    "component adb_transport_source $fixture_component_digest" \
    "component compiler $fixture_component_digest" \
    "component emergency_record_driver $fixture_component_digest" \
    "component emergency_record_provisioning $fixture_component_digest" \
    "component init_source $fixture_component_digest" \
    "component kernel_config $fixture_component_digest" \
    "component kernel_source $fixture_component_digest" \
    "component reader_source $fixture_component_digest" \
    >"$runtime_manifest"
runtime_identity="$(
    sha256sum "$runtime_manifest" | awk '{ print $1 }'
)"
other_runtime_identity="$(printf '22%.0s' {1..32})"
provisioning_identity="$(printf '33%.0s' {1..32})"
helper_bytes="reviewed-reader-helper-fixture"
helper_path="$fixture_root/expose-emergency-record-reader"
printf '%s' "$helper_bytes" >"$helper_path"
helper_sha256="$(
    sha256sum "$helper_path" | awk '{ print $1 }'
)"
recovery_image="$fixture_root/recovery-reader.img"
printf 'reviewed recovery reader fixture\n' >"$recovery_image"
recovery_image_sha256="$(
    sha256sum "$recovery_image" | awk '{ print $1 }'
)"

fake_sysfs_dir="$fixture_root/sysfs"
mkdir -p "$fake_sysfs_dir"
printf '%s\n' \
    '../../devices/virtual/expose_emergency_record/expose-emergency-record' \
    >"$fake_sysfs_dir/link.txt"
printf '%s\n' \
    'MAJOR=241' \
    'MINOR=0' \
    'DEVNAME=expose-emergency-record' \
    >"$fake_sysfs_dir/uevent.txt"
printf 'stock-kmi-emergency-record-v1\n' >"$fake_sysfs_dir/format.txt"
printf '0x0000000100000000\n' >"$fake_sysfs_dir/physical_address.txt"
printf '65536\n' >"$fake_sysfs_dir/region_size.txt"
printf '1024\n' >"$fake_sysfs_dir/slot_size.txt"
printf '512\n' >"$fake_sysfs_dir/max_payload.txt"
printf '%s\n' "$provisioning_identity" \
    >"$fake_sysfs_dir/provisioning_sha256.txt"
printf '2\n' >"$fake_sysfs_dir/record_count.txt"
printf '0\n' >"$fake_sysfs_dir/poisoned.txt"
printf '0\n' >"$fake_sysfs_dir/first_bad_slot.txt"

sysfs_identity="$(
    python3 \
        "$FORMAT_DIR/stock_kmi_emergency_record.py" \
        --sysfs-directory "$fake_sysfs_dir" \
        --major 241 \
        --minor 0 \
        --expected-provisioning-sha256 "$provisioning_identity" |
        python3 -c \
            'import json, sys; print(json.load(sys.stdin)["sysfs_identity_sha256"])'
)"

# @ref LLP 0137#stock-kmi-kernel-module-contract — exercise the complete
# post-reset evidence path with a strict same-nonce preflight/terminal pair,
# driver-zeroed free slots, and no dependency on a real phone or module load.
fake_raw_region="$fixture_root/emergency-record.raw"
python3 - \
    "$FORMAT_DIR/stock_kmi_emergency_record.py" \
    "$fake_raw_region" \
    "$provisioning_identity" <<'PY'
import importlib.util
import pathlib
import sys

module_path = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location(
    "stock_kmi_emergency_record_fixture", module_path
)
if spec is None or spec.loader is None:
    raise SystemExit("could not load emergency-record format module")
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)

preflight = b"expose-stock-kmi event=sink-preflight sink=1 nonce=1\n"
terminal = (
    b"expose-stock-kmi event=failure sink=1 "
    b"code=fixture_failure primary=fixture_failure "
    b"line=17 module=3 errno=13 taint=0 taint_errno=0 "
    b"nonce=1 detail=positive fake-adb collector fixture\n"
)
region = bytearray(module.MIN_REGION_SIZE)
for index, payload in enumerate((preflight, terminal), 1):
    start = (index - 1) * module.SLOT_SIZE
    region[start : start + module.SLOT_SIZE] = module.encode_record(
        index, payload, sys.argv[3]
    )
pathlib.Path(sys.argv[2]).write_bytes(region)
PY
if [ "$(wc -c <"$fake_raw_region" | tr -d '[:space:]')" != "65536" ]; then
    echo "ERROR: fake-ADB emergency-record region has the wrong size" >&2
    exit 1
fi

wrapper_sha256="$(
    sha256sum "$BOOT_WRAPPER" | awk '{ print $1 }'
)"
fake_adb_path="$(
    python3 - "$fake_adb" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
fake_fastboot_path="$(
    python3 - "$fake_fastboot" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
collector_path="$(
    python3 - "$COLLECTOR" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
parser_path="$(
    python3 - "$FORMAT_DIR/stock_kmi_emergency_record.py" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
fake_adb_sha256="$(sha256sum "$fake_adb_path" | awk '{ print $1 }')"
fake_fastboot_sha256="$(sha256sum "$fake_fastboot_path" | awk '{ print $1 }')"
collector_sha256="$(sha256sum "$collector_path" | awk '{ print $1 }')"
parser_sha256="$(sha256sum "$parser_path" | awk '{ print $1 }')"
host_identity_evidence="$fixture_root/host-identity-evidence.txt"
trusted_host_base_manifest="$fixture_root/trusted-host-base.manifest"
gate_a0_determination="$fixture_root/gate-a0-determination.txt"
printf 'reviewed fake host identity\n' >"$host_identity_evidence"
printf 'reviewed fake trusted host base\n' >"$trusted_host_base_manifest"
printf 'reviewed affirmative fake Gate A0 determination\n' \
    >"$gate_a0_determination"
host_identity_evidence_sha256="$(
    sha256sum "$host_identity_evidence" | awk '{ print $1 }'
)"
trusted_host_base_manifest_sha256="$(
    sha256sum "$trusted_host_base_manifest" | awk '{ print $1 }'
)"
gate_a0_determination_sha256="$(
    sha256sum "$gate_a0_determination" | awk '{ print $1 }'
)"

unauthorized_capsule="$fixture_root/unauthorized-qualification-capsule.yaml"
printf '%s\n' \
    'packet_schema: noncreditable-host-wrapper-fixture-v1' \
    'owner_authorized_phone_action: false' \
    >"$unauthorized_capsule"
unauthorized_capsule_sha256="$(
    sha256sum "$unauthorized_capsule" | awk '{ print $1 }'
)"
authorization_capsule="$fixture_root/qualification-capsule.yaml"
python3 - \
    "$authorization_capsule" \
    "$recovery_image_sha256" \
    "$runtime_identity" \
    "$helper_sha256" \
    "$wrapper_sha256" \
    "$fake_adb_path" \
    "$fake_adb_sha256" \
    "$fake_fastboot_path" \
    "$fake_fastboot_sha256" \
    "$collector_path" \
    "$collector_sha256" \
    "$parser_path" \
    "$parser_sha256" \
    "$host_identity_evidence" \
    "$host_identity_evidence_sha256" \
    "$trusted_host_base_manifest" \
    "$trusted_host_base_manifest_sha256" \
    "$gate_a0_determination" \
    "$gate_a0_determination_sha256" <<'PY'
import datetime
import json
import pathlib
import sys

now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
expires = now + datetime.timedelta(hours=1)
document = {
    "packet_schema": "n-clear-stock-kmi-item-12-qualification-v1",
    "template_status": "owner_authorized",
    "attention_class": "attended",
    "lane_id": "N-CLEAR",
    "qualification": {
        "classification": "hardening_qualification",
        "llp_0138_operation_class": "runtime_mutation",
        "creditable_phone_run": False,
        "d6_candidate": False,
        "qualifies_as_d6": False,
        "temporary_boot_only": True,
        "one_fresh_boot_per_subrun": True,
        "sequence_locked": True,
    },
    "device": {
        "serial": "FIXTURE123",
        "product": "FroggerPro",
        "current_slot": "_a",
    },
    "identity_pins": {"slot": {"reviewed": "_a"}},
    "host": {
        "adb_path": sys.argv[6],
        "adb_sha256": sys.argv[7],
        "fastboot_path": sys.argv[8],
        "fastboot_sha256": sys.argv[9],
        "adb_private_server_required": True,
        "ambient_adb_server_forbidden": True,
        "transport_process_environment_explicit_minimal": True,
        "ambient_adb_auth_material_forbidden": True,
        "recovery_transport_requires_host_adb_keys": False,
        "trusted_host_base_reviewed": True,
        "trusted_host_base_manifest_path": sys.argv[16],
        "trusted_host_base_manifest_sha256": sys.argv[17],
        "workspace_immutable_under_session_lock": True,
        "host_identity_evidence_path": sys.argv[14],
        "host_identity_evidence_sha256": sys.argv[15],
    },
    "serial_pinning": {
        "android_serial": "FIXTURE123",
        "fastboot_serial": "FIXTURE123",
        "every_device_command_explicitly_pinned": True,
        "command_transcript_reviewed_before_run": True,
    },
    "governance": {
        "gate_a0_owner_signed": True,
        "qualification_risk_owner_signed": True,
        "gate_a0_determination_path": sys.argv[18],
        "gate_a0_determination_sha256": sys.argv[19],
        "gate_a0": {
            "determination": "affirmative",
            "lawful_source": "authorized",
            "extraction_static_analysis": "authorized",
            "modified_environment_execution": "authorized",
            "provider_exposure": "restricted",
            "evidence_handling": "approved",
            "second_operator_path": "single_operator",
            "legacy_evidence": "none",
            "evidence_id": "NONCREDITABLE-HOST-FIXTURE-GATE-A0",
        },
    },
    "coordination": {
        "incompatible_claims_checked": True,
        "live_process_conflicts_checked": True,
    },
    "atomic_locks": {
        "locks_held_for_entire_session": True,
        "owner_matches_claim_register": True,
    },
    "preflight": {
        "workstream_b_items_1_through_11_passed": True,
        "exact_repo_clean": True,
        "exact_arm64_kernel_and_fixture_build_passed": True,
        "gate_a0_passed": True,
        "claims_and_locks_valid": True,
        "stock_restore_or_reboot_path_dry_reviewed": True,
        "both_sinks_built_in_and_available_before_modules": True,
        "no_modules_preloaded_baseline_proved": True,
    },
    "owner_pre_run_approval": {
        "expected_signer": "Charlie Cheever",
        "decision": "approved",
        "exact_artifact_index_reviewed": True,
        "claims_locks_and_operator_actions_reviewed": True,
        "risk_and_recovery_envelope_reviewed": True,
        "no_flash_boundary_reviewed": True,
        "signer_name": "Charlie Cheever",
        "signed_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at_utc": expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "signature_method": "attended_owner_confirmation",
        "signature_value_or_detached_path": "noncreditable-host-fixture",
    },
    "writes": {"no_flash": True},
    "restore": {
        "emergency_record_reader": {
            "image_sha256": sys.argv[2],
            "runtime_component_manifest_reviewed_sha256": sys.argv[3],
            "runtime_identity_sha256": sys.argv[3],
            "reader_helper_sha256": sys.argv[4],
            "temporary_boot_wrapper_sha256": sys.argv[5],
            "collector_path": sys.argv[10],
            "collector_sha256": sys.argv[11],
            "parser_path": sys.argv[12],
            "parser_sha256": sys.argv[13],
            "built_in_transport": True,
            "private_adb_server_required": True,
            "ambient_adb_server_forbidden": True,
            "transport_process_environment_explicit_minimal": True,
            "ambient_adb_auth_material_forbidden": True,
            "expected_proc_modules_empty_before_and_after_collection": True,
            "expected_kernel_modprobe_empty_before_and_after_collection": True,
            "expected_kernel_modules_disabled_1_before_and_after_collection": True,
        }
    },
}
pathlib.Path(sys.argv[1]).write_text(
    json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n",
    encoding="utf-8",
)
PY
authorization_capsule_sha256="$(
    sha256sum "$authorization_capsule" | awk '{ print $1 }'
)"
fake_cmdline="expose_emergency_record=0x0000000100000000,0x0000000000010000,$provisioning_identity"
fixture_boot_id="11111111-2222-3333-4444-555555555555"
boot_transcript="$fixture_root/recovery-boot.transcript"

reset_fake_transport_control() {
    if [ -d "$fake_transport_control" ] &&
            compgen -G "$fake_transport_control/server-*.active" >/dev/null; then
        echo "ERROR: a private fake adb server survived its invocation" >&2
        exit 1
    fi
    rm -rf -- "$fake_transport_control"
    mkdir -p "$fake_transport_control"
    printf 'FIXTURE123' >"$fake_transport_control/EXPECTED_SERIAL"
    printf '%s\n' "$fixture_boot_id" >"$fake_transport_control/BOOT_ID"
    : >"$fake_transport_control/PROC_MODULES"
    printf '\n' >"$fake_transport_control/MODPROBE"
    printf '1\n' >"$fake_transport_control/MODULES_DISABLED"
    printf '%s' "$runtime_identity" \
        >"$fake_transport_control/RUNTIME_IDENTITY"
    printf '%s' "$runtime_manifest" \
        >"$fake_transport_control/RUNTIME_MANIFEST_PATH"
    printf '%s' "$runtime_identity" \
        >"$fake_transport_control/HELPER_IDENTITY"
    printf '%s' "$helper_path" >"$fake_transport_control/HELPER_PATH"
    printf 'f1:0' >"$fake_transport_control/RDEV"
    printf '%s' "$fake_cmdline" >"$fake_transport_control/CMDLINE"
    printf '%s' "$fake_sysfs_dir" >"$fake_transport_control/SYSFS_DIR"
    printf '%s' "$fake_raw_region" >"$fake_transport_control/RAW_REGION_PATH"
    printf 'FroggerPro' >"$fake_transport_control/FASTBOOT_PRODUCT"
    printf 'a' >"$fake_transport_control/FASTBOOT_CURRENT_SLOT"
}

set_fake_control_text() {
    local name="$1"
    local value="$2"
    printf '%s' "$value" >"$fake_transport_control/$name"
}

set_fake_control_bytes() {
    local name="$1"
    local value="$2"
    printf '%b' "$value" >"$fake_transport_control/$name"
}

# Poison every ambient transport selector/auth/loader variable. Production
# transport subprocesses use an explicit minimal environment; the fake tools
# reject the invocation if any of these survive.
export ADB_SERVER_SOCKET="tcp:127.0.0.1:5037"
export ANDROID_ADB_SERVER_PORT="5037"
export ADB_VENDOR_KEYS="$fixture_root/ambient-adb-keys-must-not-be-read"
export LD_PRELOAD=""
export LD_LIBRARY_PATH="$fixture_root/ambient-ld-library-path"
export DYLD_INSERT_LIBRARIES=""
export DYLD_LIBRARY_PATH="$fixture_root/ambient-dyld-library-path"

reset_fake_transport_control
fake_fastboot_log="$fake_transport_control/FASTBOOT_LOG"
wrong_wrapper_sha256="$(printf '88%.0s' {1..32})"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_FASTBOOT_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_FASTBOOT_EXPECTED_IMAGE_SHA256="$recovery_image_sha256" \
        FAKE_FASTBOOT_LOG="$fake_fastboot_log" \
        "$BOOT_WRAPPER" --execute \
        --serial FIXTURE123 \
        --expected-wrapper-sha256 "$wrong_wrapper_sha256" \
        --recovery-image "$recovery_image" \
        --expected-recovery-image-sha256 "$recovery_image_sha256" \
        --runtime-identity-sha256 "$runtime_identity" \
        --reader-helper-sha256 "$helper_sha256" \
        --authorization-capsule "$unauthorized_capsule" \
        --expected-authorization-capsule-sha256 \
            "$unauthorized_capsule_sha256" \
        --output-transcript "$fixture_root/rejected-boot.transcript" \
        >"$fixture_root/wrong-wrapper.stdout" \
        2>"$fixture_root/wrong-wrapper.stderr"; then
    echo "ERROR: temporary-boot wrapper accepted an unreviewed self digest" >&2
    exit 1
fi
grep -Fq 'wrapper differs from the owner-reviewed digest' \
    "$fixture_root/wrong-wrapper.stderr"
if [ -e "$fixture_root/rejected-boot.transcript" ] ||
        [ -e "$fake_fastboot_log" ]; then
    echo "ERROR: temporary-boot wrapper acted before self-digest admission" >&2
    exit 1
fi

reset_fake_transport_control
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_FASTBOOT_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_FASTBOOT_EXPECTED_IMAGE_SHA256="$recovery_image_sha256" \
        FAKE_FASTBOOT_LOG="$fake_fastboot_log" \
        "$BOOT_WRAPPER" --execute \
        --serial FIXTURE123 \
        --expected-wrapper-sha256 "$wrapper_sha256" \
        --recovery-image "$recovery_image" \
        --expected-recovery-image-sha256 "$recovery_image_sha256" \
        --runtime-identity-sha256 "$runtime_identity" \
        --reader-helper-sha256 "$helper_sha256" \
        --authorization-capsule "$unauthorized_capsule" \
        --expected-authorization-capsule-sha256 \
            "$unauthorized_capsule_sha256" \
        --output-transcript "$fixture_root/unauthorized-boot.transcript" \
        >"$fixture_root/unauthorized-wrapper.stdout" \
        2>"$fixture_root/unauthorized-wrapper.stderr"; then
    echo "ERROR: temporary-boot wrapper accepted a non-authorizing capsule" >&2
    exit 1
fi
grep -Fq 'authorization capsule' "$fixture_root/unauthorized-wrapper.stderr"
if [ -e "$fixture_root/unauthorized-boot.transcript" ] ||
        [ -e "$fake_fastboot_log" ]; then
    echo "ERROR: temporary-boot wrapper acted before capsule authorization" >&2
    exit 1
fi

detached_capsule="$fixture_root/unverified-detached-capsule.yaml"
python3 - "$authorization_capsule" "$detached_capsule" <<'PY'
import json
import pathlib
import sys

document = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
document["owner_pre_run_approval"]["signature_method"] = "detached_signature"
document["owner_pre_run_approval"][
    "signature_value_or_detached_path"
] = "/nonexistent/unverified-owner-signature"
pathlib.Path(sys.argv[2]).write_text(
    json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n",
    encoding="utf-8",
)
PY
detached_capsule_sha256="$(
    sha256sum "$detached_capsule" | awk '{ print $1 }'
)"
reset_fake_transport_control
if PATH="$fixture_root/bin:$PATH" \
        "$BOOT_WRAPPER" --execute \
        --serial FIXTURE123 \
        --expected-wrapper-sha256 "$wrapper_sha256" \
        --recovery-image "$recovery_image" \
        --expected-recovery-image-sha256 "$recovery_image_sha256" \
        --runtime-identity-sha256 "$runtime_identity" \
        --reader-helper-sha256 "$helper_sha256" \
        --authorization-capsule "$detached_capsule" \
        --expected-authorization-capsule-sha256 \
            "$detached_capsule_sha256" \
        --output-transcript "$fixture_root/detached-boot.transcript" \
        >"$fixture_root/detached-wrapper.stdout" \
        2>"$fixture_root/detached-wrapper.stderr"; then
    echo "ERROR: temporary-boot wrapper accepted an unverified detached signature" >&2
    exit 1
fi
grep -Fq 'requires live attended owner confirmation' \
    "$fixture_root/detached-wrapper.stderr"
if [ -e "$fixture_root/detached-boot.transcript" ] ||
        [ -s "$fake_fastboot_log" ]; then
    echo "ERROR: detached-signature rejection reached a device operation" >&2
    exit 1
fi

reset_fake_transport_control
set_fake_control_text FASTBOOT_PRODUCT "NotFroggerPro"
wrong_product_log="$fake_transport_control/FASTBOOT_LOG"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_FASTBOOT_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_FASTBOOT_EXPECTED_IMAGE_SHA256="$recovery_image_sha256" \
        FAKE_FASTBOOT_PRODUCT="NotFroggerPro" \
        FAKE_FASTBOOT_LOG="$wrong_product_log" \
        "$BOOT_WRAPPER" --execute \
        --serial FIXTURE123 \
        --expected-wrapper-sha256 "$wrapper_sha256" \
        --recovery-image "$recovery_image" \
        --expected-recovery-image-sha256 "$recovery_image_sha256" \
        --runtime-identity-sha256 "$runtime_identity" \
        --reader-helper-sha256 "$helper_sha256" \
        --authorization-capsule "$authorization_capsule" \
        --expected-authorization-capsule-sha256 \
            "$authorization_capsule_sha256" \
        --output-transcript "$fixture_root/wrong-product.transcript" \
        >"$fixture_root/wrong-product.stdout" \
        2>"$fixture_root/wrong-product.stderr"; then
    echo "ERROR: temporary-boot wrapper accepted the wrong fastboot product" >&2
    exit 1
fi
grep -Fq 'fastboot product differs from the authorized capsule' \
    "$fixture_root/wrong-product.stderr"
if [ -e "$fixture_root/wrong-product.transcript" ] ||
        [ "$(/bin/cat "$wrong_product_log")" != "getvar:product" ]; then
    echo "ERROR: wrong-product wrapper fixture reached fastboot boot" >&2
    exit 1
fi

reset_fake_transport_control
set_fake_control_text FASTBOOT_CURRENT_SLOT "b"
wrong_slot_log="$fake_transport_control/FASTBOOT_LOG"
if PATH="$fixture_root/bin:$PATH" \
        "$BOOT_WRAPPER" --execute \
        --serial FIXTURE123 \
        --expected-wrapper-sha256 "$wrapper_sha256" \
        --recovery-image "$recovery_image" \
        --expected-recovery-image-sha256 "$recovery_image_sha256" \
        --runtime-identity-sha256 "$runtime_identity" \
        --reader-helper-sha256 "$helper_sha256" \
        --authorization-capsule "$authorization_capsule" \
        --expected-authorization-capsule-sha256 \
            "$authorization_capsule_sha256" \
        --output-transcript "$fixture_root/wrong-slot.transcript" \
        >"$fixture_root/wrong-slot.stdout" \
        2>"$fixture_root/wrong-slot.stderr"; then
    echo "ERROR: temporary-boot wrapper accepted the wrong live slot" >&2
    exit 1
fi
grep -Fq 'current slot differs from the authorized capsule' \
    "$fixture_root/wrong-slot.stderr"
if [ -e "$fixture_root/wrong-slot.transcript" ] ||
        [ "$(/bin/cat "$wrong_slot_log")" != \
            $'getvar:product\ngetvar:current-slot' ]; then
    echo "ERROR: wrong-slot wrapper fixture reached fastboot boot" >&2
    exit 1
fi

reset_fake_transport_control
PATH="$fixture_root/bin:$PATH" \
    FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
    FAKE_ADB_BOOT_ID="$fixture_boot_id" \
    FAKE_FASTBOOT_EXPECTED_SERIAL="FIXTURE123" \
    FAKE_FASTBOOT_EXPECTED_IMAGE_SHA256="$recovery_image_sha256" \
    FAKE_FASTBOOT_PRODUCT="FroggerPro" \
    FAKE_FASTBOOT_LOG="$fake_fastboot_log" \
    "$BOOT_WRAPPER" --execute \
    --serial FIXTURE123 \
    --expected-wrapper-sha256 "$wrapper_sha256" \
    --recovery-image "$recovery_image" \
    --expected-recovery-image-sha256 "$recovery_image_sha256" \
    --runtime-identity-sha256 "$runtime_identity" \
    --reader-helper-sha256 "$helper_sha256" \
    --authorization-capsule "$authorization_capsule" \
    --expected-authorization-capsule-sha256 \
        "$authorization_capsule_sha256" \
    --output-transcript "$boot_transcript" \
    >"$fixture_root/boot-wrapper.stdout" \
    2>"$fixture_root/boot-wrapper.stderr"
if [ "$(cat "$fake_fastboot_log")" != \
        $'getvar:product\ngetvar:current-slot\nboot' ]; then
    echo "ERROR: temporary-boot wrapper issued the wrong fake operations" >&2
    exit 1
fi
wrapper_adb_invocations="$fixture_root/wrapper-adb-invocations.txt"
cp "$fake_transport_control/INVOCATIONS" "$wrapper_adb_invocations"
python3 - "$wrapper_adb_invocations" <<'PY'
import pathlib
import re
import sys

lines = pathlib.Path(sys.argv[1]).read_text(encoding="ascii").splitlines()
endpoints = []
for line in lines:
    match = re.search(r"endpoint=(tcp:127\.0\.0\.1:([1-9][0-9]{3,4}))", line)
    if match is None or match.group(2) == "5037":
        raise SystemExit("wrapper fake adb invocation used a non-private endpoint")
    endpoints.append(match.group(1))
if len(set(endpoints)) != 1:
    raise SystemExit("wrapper fake adb invocation crossed private endpoints")
if not lines[0].startswith("start ") or not lines[-1].startswith("kill "):
    raise SystemExit("wrapper fake adb lifecycle is incomplete")
if sum(line.startswith("start ") for line in lines) != 1 or sum(
    line.startswith("kill ") for line in lines
) != 1:
    raise SystemExit("wrapper fake adb lifecycle is noncanonical")
PY
boot_transcript_sha256="$(
    sha256sum "$boot_transcript" | awk '{ print $1 }'
)"
collector_args=(
    --serial FIXTURE123
    --expected-product FroggerPro
    --expected-current-slot _a
    --expected-provisioning-sha256 "$provisioning_identity"
    --expected-sysfs-identity-sha256 "$sysfs_identity"
    --expected-major 241
    --expected-minor 0
    --expected-physical-address 0x0000000100000000
    --expected-region-size 0x0000000000010000
    --expected-nonce 1
    --expected-event failure
    --expected-failure-code fixture_failure
    --expected-primary-failure-code fixture_failure
    --recovery-image "$recovery_image"
    --expected-recovery-image-sha256 "$recovery_image_sha256"
    --recovery-runtime-manifest "$runtime_manifest"
    --expected-recovery-runtime-identity-sha256 "$runtime_identity"
    --expected-reader-helper-sha256 "$helper_sha256"
    --recovery-boot-transcript "$boot_transcript"
    --expected-recovery-boot-transcript-sha256 "$boot_transcript_sha256"
    --expected-recovery-boot-wrapper-sha256 "$wrapper_sha256"
    --expected-authorization-capsule-sha256 "$authorization_capsule_sha256"
    --expected-adb-path "$fake_adb_path"
    --expected-adb-sha256 "$fake_adb_sha256"
    --expected-fastboot-path "$fake_fastboot_path"
    --expected-fastboot-sha256 "$fake_fastboot_sha256"
    --expected-collector-path "$collector_path"
    --expected-collector-sha256 "$collector_sha256"
    --expected-parser-path "$parser_path"
    --expected-parser-sha256 "$parser_sha256"
)

reset_fake_transport_control
set_fake_control_bytes BOOT_ID \
    'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee\n'
stale_boot_id_stderr="$fixture_root/stale-boot-id.stderr"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" \
        "$COLLECTOR" \
        --output-dir "$fixture_root/stale-boot-id-output" \
        "${collector_args[@]}" \
        >"$fixture_root/stale-boot-id.stdout" \
        2>"$stale_boot_id_stderr"; then
    echo "ERROR: collector accepted a transcript from another recovery boot" >&2
    exit 1
fi
grep -Fq 'transcript is stale or belongs to another boot' \
    "$stale_boot_id_stderr"

reset_fake_transport_control
set_fake_control_bytes PROC_MODULES_BEFORE \
    'unexpected_module 1 0 - Live 0x0\n'
initial_modules_stderr="$fixture_root/initial-modules.stderr"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_ADB_PROC_MODULES_BEFORE='unexpected_module 1 0 - Live 0x0\n' \
        "$COLLECTOR" \
        --output-dir "$fixture_root/initial-modules-output" \
        "${collector_args[@]}" \
        >"$fixture_root/initial-modules.stdout" \
        2>"$initial_modules_stderr"; then
    echo "ERROR: collector accepted a recovery with a preloaded module" >&2
    exit 1
fi
grep -Fq 'recovery reader loaded modules' "$initial_modules_stderr"

reset_fake_transport_control
set_fake_control_bytes MODPROBE_BEFORE '/sbin/modprobe\n'
initial_modprobe_stderr="$fixture_root/initial-modprobe.stderr"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_ADB_MODPROBE_BEFORE='/sbin/modprobe\n' \
        "$COLLECTOR" \
        --output-dir "$fixture_root/initial-modprobe-output" \
        "${collector_args[@]}" \
        >"$fixture_root/initial-modprobe.stdout" \
        2>"$initial_modprobe_stderr"; then
    echo "ERROR: collector accepted nonempty recovery kernel.modprobe" >&2
    exit 1
fi
grep -Fq 'recovery kernel did not irreversibly disable module loading' \
    "$initial_modprobe_stderr"

reset_fake_transport_control
set_fake_control_bytes MODULES_DISABLED_BEFORE '0\n'
initial_modules_disabled_stderr="$fixture_root/initial-modules-disabled.stderr"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_ADB_MODULES_DISABLED_BEFORE='0\n' \
        "$COLLECTOR" \
        --output-dir "$fixture_root/initial-modules-disabled-output" \
        "${collector_args[@]}" \
        >"$fixture_root/initial-modules-disabled.stdout" \
        2>"$initial_modules_disabled_stderr"; then
    echo "ERROR: collector accepted recovery module loading still enabled" >&2
    exit 1
fi
grep -Fq 'recovery kernel did not irreversibly disable module loading' \
    "$initial_modules_disabled_stderr"

reset_fake_transport_control
set_fake_control_text RUNTIME_IDENTITY "$other_runtime_identity"
wrong_runtime_stderr="$fixture_root/wrong-runtime.stderr"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_ADB_RUNTIME_IDENTITY="$other_runtime_identity" \
        FAKE_ADB_RUNTIME_MANIFEST_PATH="$runtime_manifest" \
        FAKE_ADB_HELPER_IDENTITY="$runtime_identity" \
        FAKE_ADB_HELPER_PATH="$helper_path" \
        FAKE_ADB_RDEV="f1:0" \
        FAKE_ADB_CMDLINE="$fake_cmdline" \
        FAKE_ADB_SYSFS_DIR="$fake_sysfs_dir" \
        FAKE_ADB_RAW_REGION_PATH="$fake_raw_region" \
        "$COLLECTOR" \
        --output-dir "$fixture_root/wrong-runtime-output" \
        "${collector_args[@]}" \
        >"$fixture_root/wrong-runtime.stdout" \
        2>"$wrong_runtime_stderr"; then
    echo "ERROR: collector accepted the wrong recovery runtime identity" >&2
    exit 1
fi
grep -Fq 'recovery-reader runtime identity differs from reviewed input' \
    "$wrong_runtime_stderr"

reset_fake_transport_control
set_fake_control_text RDEV "f2:0"
wrong_rdev_stderr="$fixture_root/wrong-rdev.stderr"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_ADB_RUNTIME_IDENTITY="$runtime_identity" \
        FAKE_ADB_RUNTIME_MANIFEST_PATH="$runtime_manifest" \
        FAKE_ADB_HELPER_IDENTITY="$runtime_identity" \
        FAKE_ADB_HELPER_PATH="$helper_path" \
        FAKE_ADB_RDEV="f2:0" \
        FAKE_ADB_CMDLINE="$fake_cmdline" \
        FAKE_ADB_SYSFS_DIR="$fake_sysfs_dir" \
        FAKE_ADB_RAW_REGION_PATH="$fake_raw_region" \
        "$COLLECTOR" \
        --output-dir "$fixture_root/wrong-rdev-output" \
        "${collector_args[@]}" \
        >"$fixture_root/wrong-rdev.stdout" \
        2>"$wrong_rdev_stderr"; then
    echo "ERROR: collector accepted a device node with the wrong rdev" >&2
    exit 1
fi
grep -Fq 'emergency-record device node has the wrong rdev' \
    "$wrong_rdev_stderr"

post_policy_state="$fixture_root/post-policy-state"
reset_fake_transport_control
set_fake_control_text STATE_DIR "$post_policy_state"
set_fake_control_bytes PROC_MODULES_AFTER \
    'late_module 1 0 - Live 0x0\n'
post_policy_stderr="$fixture_root/post-policy.stderr"
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_ADB_STATE_DIR="$post_policy_state" \
        FAKE_ADB_PROC_MODULES_AFTER='late_module 1 0 - Live 0x0\n' \
        FAKE_ADB_RUNTIME_IDENTITY="$runtime_identity" \
        FAKE_ADB_RUNTIME_MANIFEST_PATH="$runtime_manifest" \
        FAKE_ADB_HELPER_IDENTITY="$runtime_identity" \
        FAKE_ADB_HELPER_PATH="$helper_path" \
        FAKE_ADB_RDEV="f1:0" \
        FAKE_ADB_CMDLINE="$fake_cmdline" \
        FAKE_ADB_SYSFS_DIR="$fake_sysfs_dir" \
        FAKE_ADB_RAW_REGION_PATH="$fake_raw_region" \
        "$COLLECTOR" \
        --output-dir "$fixture_root/post-policy-output" \
        "${collector_args[@]}" \
        >"$fixture_root/post-policy.stdout" \
        2>"$post_policy_stderr"; then
    echo "ERROR: collector accepted post-read recovery module-policy drift" >&2
    exit 1
fi
grep -Fq 'recovery boot or module/autoload state changed during collection' \
    "$post_policy_stderr"

malformed_boot_transcript="$fixture_root/recovery-boot-malformed.transcript"
cp "$boot_transcript" "$malformed_boot_transcript"
chmod 0600 "$malformed_boot_transcript"
printf 'unexpected_trailing_field=yes\n' >>"$malformed_boot_transcript"
malformed_boot_transcript_sha256="$(
    sha256sum "$malformed_boot_transcript" | awk '{ print $1 }'
)"
malformed_collector_args=("${collector_args[@]}")
for ((argument_index = 0;
        argument_index < ${#malformed_collector_args[@]};
        argument_index++)); do
    case "${malformed_collector_args[$argument_index]}" in
        --recovery-boot-transcript)
            malformed_collector_args[argument_index + 1]="$malformed_boot_transcript"
            ;;
        --expected-recovery-boot-transcript-sha256)
            malformed_collector_args[argument_index + 1]="$malformed_boot_transcript_sha256"
            ;;
    esac
done
malformed_transcript_stderr="$fixture_root/malformed-transcript.stderr"
reset_fake_transport_control
if PATH="$fixture_root/bin:$PATH" \
        FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
        FAKE_ADB_BOOT_ID="$fixture_boot_id" \
        FAKE_ADB_RUNTIME_IDENTITY="$runtime_identity" \
        FAKE_ADB_RUNTIME_MANIFEST_PATH="$runtime_manifest" \
        FAKE_ADB_HELPER_IDENTITY="$runtime_identity" \
        FAKE_ADB_HELPER_PATH="$helper_path" \
        FAKE_ADB_RDEV="f1:0" \
        FAKE_ADB_CMDLINE="$fake_cmdline" \
        FAKE_ADB_SYSFS_DIR="$fake_sysfs_dir" \
        FAKE_ADB_RAW_REGION_PATH="$fake_raw_region" \
        "$COLLECTOR" \
        --output-dir "$fixture_root/malformed-transcript-output" \
        "${malformed_collector_args[@]}" \
        >"$fixture_root/malformed-transcript.stdout" \
        2>"$malformed_transcript_stderr"; then
    echo "ERROR: collector accepted a transcript with an extra field" >&2
    exit 1
fi
grep -Fq 'recovery boot transcript' "$malformed_transcript_stderr"

positive_output="$fixture_root/positive-output"
reset_fake_transport_control
set_fake_control_text STATE_DIR "$fixture_root/positive-state"
PATH="$fixture_root/bin:$PATH" \
    FAKE_ADB_EXPECTED_SERIAL="FIXTURE123" \
    FAKE_ADB_BOOT_ID="$fixture_boot_id" \
    FAKE_ADB_STATE_DIR="$fixture_root/positive-state" \
    FAKE_ADB_RUNTIME_IDENTITY="$runtime_identity" \
    FAKE_ADB_RUNTIME_MANIFEST_PATH="$runtime_manifest" \
    FAKE_ADB_HELPER_IDENTITY="$runtime_identity" \
    FAKE_ADB_HELPER_PATH="$helper_path" \
    FAKE_ADB_RDEV="f1:0" \
    FAKE_ADB_CMDLINE="$fake_cmdline" \
    FAKE_ADB_SYSFS_DIR="$fake_sysfs_dir" \
    FAKE_ADB_RAW_REGION_PATH="$fake_raw_region" \
    "$COLLECTOR" \
    --output-dir "$positive_output" \
    "${collector_args[@]}" \
    >"$fixture_root/positive.stdout" \
    2>"$fixture_root/positive.stderr"

python3 - "$fake_transport_control/INVOCATIONS" <<'PY'
import pathlib
import re
import sys

lines = pathlib.Path(sys.argv[1]).read_text(encoding="ascii").splitlines()
endpoints = []
for line in lines:
    match = re.search(r"endpoint=(tcp:127\.0\.0\.1:([1-9][0-9]{3,4}))", line)
    if match is None or match.group(2) == "5037":
        raise SystemExit("collector fake adb invocation used a non-private endpoint")
    endpoints.append(match.group(1))
if len(set(endpoints)) != 1:
    raise SystemExit("collector fake adb invocation crossed private endpoints")
if not lines[0].startswith("start ") or not lines[-1].startswith("kill "):
    raise SystemExit("collector fake adb lifecycle is incomplete")
if sum(line.startswith("start ") for line in lines) != 1 or sum(
    line.startswith("kill ") for line in lines
) != 1:
    raise SystemExit("collector fake adb lifecycle is noncanonical")
PY
cmp -s "$fake_raw_region" "$positive_output/emergency-record.raw"
cmp -s "$boot_transcript" \
    "$positive_output/inputs/recovery-boot-transcript.txt"
if [ -s "$positive_output/proc-modules.txt" ] ||
        [ -s "$positive_output/proc-modules-after.txt" ] ||
        ! cmp -s \
            "$positive_output/proc-modules.txt" \
            "$positive_output/proc-modules-after.txt" ||
        ! cmp -s \
            "$positive_output/kernel-modprobe.txt" \
            "$positive_output/kernel-modprobe-after.txt" ||
        ! cmp -s \
            "$positive_output/kernel-modules-disabled.txt" \
            "$positive_output/kernel-modules-disabled-after.txt" ||
        [ "$(wc -c <"$positive_output/kernel-modprobe.txt" |
            tr -d '[:space:]')" != "1" ] ||
        [ "$(wc -c <"$positive_output/kernel-modules-disabled.txt" |
            tr -d '[:space:]')" != "2" ]; then
    echo "ERROR: positive collector fixture lost exact module policy state" >&2
    exit 1
fi
if [ "$(od -An -tx1 "$positive_output/kernel-modprobe.txt" |
        tr -d '[:space:]')" != "0a" ] ||
        [ "$(od -An -tx1 "$positive_output/kernel-modules-disabled.txt" |
            tr -d '[:space:]')" != "310a" ]; then
    echo "ERROR: positive collector module policy bytes are noncanonical" >&2
    exit 1
fi
grep -Fxq 'record_count=2' "$positive_output/summary.txt"
grep -Fxq 'matched_event=failure' "$positive_output/summary.txt"
grep -Fxq 'matched_nonce=1' "$positive_output/summary.txt"
grep -Fxq 'matched_failure_code=fixture_failure' "$positive_output/summary.txt"
grep -Fxq 'matched_primary_failure_code=fixture_failure' \
    "$positive_output/summary.txt"
grep -Fxq 'matched_preflight_sequence=1' "$positive_output/summary.txt"
grep -Fxq 'matched_terminal_sequence=2' "$positive_output/summary.txt"
grep -Fxq "recovery_boot_wrapper_sha256=$wrapper_sha256" \
    "$positive_output/summary.txt"
grep -Fxq "authorization_capsule_sha256=$authorization_capsule_sha256" \
    "$positive_output/summary.txt"
grep -Fxq 'current_slot=_a' "$positive_output/summary.txt"
grep -Fxq 'transport_environment=explicit_minimal_private_home' \
    "$positive_output/summary.txt"
grep -Fxq 'ambient_adb_server_used=no' "$positive_output/summary.txt"
grep -Fxq 'terminated=yes' \
    "$positive_output/collection-adb-server.lifecycle.txt"
if grep -Fq ':5037' \
        "$positive_output/collection-adb-server.lifecycle.txt" ||
        compgen -G "$fake_transport_control/server-*.active" >/dev/null; then
    echo "ERROR: positive collector used or retained an ambient adb server" >&2
    exit 1
fi
grep -Fxq 'poisoned_sysfs=0' "$positive_output/summary.txt"

python3 - "$positive_output" <<'PY'
import hashlib
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
manifest_path = root / "sha256sums.txt"
manifest = manifest_path.read_bytes()
if not manifest.endswith(b"\n"):
    raise SystemExit("positive collector SHA-256 manifest is not LF-terminated")
seen = set()
for line in manifest.decode("ascii").splitlines():
    match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_./-]+)", line)
    if match is None:
        raise SystemExit("positive collector SHA-256 manifest is noncanonical")
    digest, relative = match.groups()
    if relative in seen:
        raise SystemExit("positive collector SHA-256 manifest has a duplicate")
    seen.add(relative)
    path = root / relative
    if not path.is_file() or path.is_symlink():
        raise SystemExit(f"manifest path is not a regular file: {relative}")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"manifest digest mismatch: {relative}")
required = {
    "emergency-record.raw",
    "emergency-record.json",
    "summary.txt",
    "sysfs-identity.json",
    "collection-adb-server.lifecycle.txt",
    "inputs/recovery-reader.img",
    "inputs/runtime-components.manifest",
    "inputs/recovery-boot-transcript.txt",
}
if not required.issubset(seen):
    raise SystemExit("positive collector SHA-256 manifest lacks required evidence")
manifest_sha256 = hashlib.sha256(manifest).hexdigest()
expected_complete = (
    "stock-kmi-emergency-record-collection-complete-v1\n"
    f"sha256sums_sha256={manifest_sha256}\n"
).encode("ascii")
if (root / "collection.complete").read_bytes() != expected_complete:
    raise SystemExit("positive collector completion marker is not manifest-bound")
PY

host_compiler_path="$(
    python3 - "$(command -v cc)" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
host_compiler_sha256="$(
    sha256sum "$host_compiler_path" | awk '{ print $1 }'
)"
reader_source_sha256="$(
    sha256sum "$READER_SOURCE" | awk '{ print $1 }'
)"
builder_manifest="$fixture_root/builder-runtime-components.manifest"
printf '%s\n' \
    "stock-kmi-recovery-reader-runtime-v1" \
    "component adb_transport_config $fixture_component_digest" \
    "component adb_transport_source $fixture_component_digest" \
    "component compiler $host_compiler_sha256" \
    "component emergency_record_driver $fixture_component_digest" \
    "component emergency_record_provisioning $fixture_component_digest" \
    "component init_source $fixture_component_digest" \
    "component kernel_config $fixture_component_digest" \
    "component kernel_source $fixture_component_digest" \
    "component reader_source $reader_source_sha256" \
    >"$builder_manifest"
builder_output="$fixture_root/reader-builder-output"
STOCK_KMI_READER_HOST_TEST=1 \
    AARCH64_CC="$host_compiler_path" \
    "$READER_BUILDER" "$builder_manifest" "$builder_output" \
    >"$fixture_root/reader-builder.stdout"
builder_identity="$(
    sha256sum "$builder_manifest" | awk '{ print $1 }'
)"
if [ "$(cat "$builder_output/initramfs/etc/expose-recovery-reader.identity")" != \
        "$builder_identity" ] ||
        [ "$("$builder_output/initramfs/expose-emergency-record-reader" --identity)" != \
            "$builder_identity" ] ||
        ! cmp -s \
            "$builder_manifest" \
            "$builder_output/initramfs/etc/expose-recovery-reader.runtime-manifest"; then
    echo "ERROR: executable recovery-reader builder fixture differs from inputs" >&2
    exit 1
fi

python3 -m unittest -v \
    "$FORMAT_DIR/test_stock_kmi_emergency_record.py" \
    "$FORMAT_DIR/test_expose_emergency_record_reader.py"

if [ -n "${KERNEL_BASE_DIR:-}" ]; then
    if [ ! -d "$KERNEL_BASE_DIR/.git" ] && [ ! -f "$KERNEL_BASE_DIR/.git" ]; then
        echo "ERROR: KERNEL_BASE_DIR is not a git worktree" >&2
        exit 1
    fi
    git -C "$KERNEL_BASE_DIR" apply --check "$PATCH"
    echo "Exact-kernel patch apply check: PASS"
else
    echo "Exact-kernel patch apply check: SKIP (set KERNEL_BASE_DIR)"
fi

echo "Stock-KMI emergency-record host/static checks: PASS"
