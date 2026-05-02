#!/system/bin/sh
# Capture a stock Android USB HAL trace bundle for LLP 0132.

set -eu

usage() {
    cat <<'USAGE'
usage: scenario.sh --scenario NAME --phone LABEL [options]

Options:
  --scenario NAME       idle_no_hub | hub_attach | key_press | gadget_to_host
  --phone LABEL         lowercase phone label, e.g. nothing-pink
  --seq NNN             retry sequence for this phone/scenario/start day (default: 001)
  --output-root DIR     bundle parent (default: $EXPOSE_BUILD/oracle-bundles)
  --duration SEC        capture window after START marker (default varies by scenario)
  --usb-hal-pid PID     override automatic HAL PID lookup
  --dry-run             create bundle layout and manifest without tracing
USAGE
}

die() {
    echo "ERROR: $*" >&2
    exit 1
}

require_cmd() {
    command -v "$1" >/dev/null 2>&1 || die "missing command: $1"
}

SCENARIO=""
PHONE=""
SEQ="001"
OUTPUT_ROOT=""
DURATION=""
USB_HAL_PID="${USB_HAL_PID:-}"
DRY_RUN=0

while [ "$#" -gt 0 ]; do
    case "$1" in
        --scenario)
            SCENARIO="${2:-}"
            shift 2
            ;;
        --phone)
            PHONE="${2:-}"
            shift 2
            ;;
        --seq)
            SEQ="${2:-}"
            shift 2
            ;;
        --output-root)
            OUTPUT_ROOT="${2:-}"
            shift 2
            ;;
        --duration)
            DURATION="${2:-}"
            shift 2
            ;;
        --usb-hal-pid)
            USB_HAL_PID="${2:-}"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            die "unknown argument: $1"
            ;;
    esac
done

[ -n "$SCENARIO" ] || die "--scenario is required"
[ -n "$PHONE" ] || die "--phone is required"

case "$SCENARIO" in
    idle_no_hub) DEFAULT_DURATION=30 ;;
    hub_attach) DEFAULT_DURATION=15 ;;
    key_press) DEFAULT_DURATION=5 ;;
    gadget_to_host) DEFAULT_DURATION=20 ;;
    *) die "unknown scenario: $SCENARIO" ;;
esac

DURATION="${DURATION:-$DEFAULT_DURATION}"

if [ -z "$OUTPUT_ROOT" ]; then
    if [ -n "${EXPOSE_BUILD:-}" ]; then
        OUTPUT_ROOT="$EXPOSE_BUILD/oracle-bundles"
    elif [ -n "${EXPOSE_BUILD_ROOT:-}" ]; then
        OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/oracle-bundles"
    else
        OUTPUT_ROOT="/data/local/tmp/expose-build/oracle-bundles"
    fi
fi

require_cmd date
require_cmd mkdir
require_cmd df
require_cmd awk

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
CAPTURE_ID="${STAMP}-${PHONE}-${SCENARIO}-${SEQ}"
BUNDLE="$OUTPUT_ROOT/$CAPTURE_ID"
RAW="$BUNDLE/raw"
DECODED="$BUNDLE/decoded"
STAGE0="$BUNDLE/stage0"
CYNTHION="$BUNDLE/cynthion"

mkdir -p "$RAW/sysfs.pre" "$RAW/sysfs.post" "$DECODED" "$STAGE0" "$CYNTHION"

free_kb="$(df -k "$OUTPUT_ROOT" 2>/dev/null | awk 'NR==2 {print $4}')"
if [ -n "$free_kb" ] && [ "$free_kb" -lt 2097152 ]; then
    die "need at least 2 GiB free under $OUTPUT_ROOT; saw ${free_kb} KiB"
fi

if [ "$DRY_RUN" -eq 0 ] && [ "$(id -u 2>/dev/null || echo 9999)" != "0" ]; then
    die "root is required unless --dry-run is used"
fi

mono_ns() {
    awk '{printf "%d\n", $1 * 1000000000}' /proc/uptime 2>/dev/null || echo 0
}

wall_ns() {
    date +%s%N 2>/dev/null || awk 'BEGIN{srand(); printf "%d000000000\n", srand()}'
}

write_marker() {
    label="$1"
    mono="$(mono_ns)"
    wall="$(wall_ns)"
    printf '%s\t%s\t%s\n' "$mono" "$wall" "$label" >>"$BUNDLE/markers.txt"
    if [ -w /sys/kernel/tracing/trace_marker ]; then
        (printf '%s\n' "$label" >/sys/kernel/tracing/trace_marker) 2>/dev/null || true
    fi
    if command -v getprop >/dev/null 2>&1 && command -v log >/dev/null 2>&1; then
        log -t expose_usb_trace_marker "$label" >/dev/null 2>&1 || true
    fi
}

resolve_usb_hal_pid() {
    if [ -n "$USB_HAL_PID" ]; then
        echo "$USB_HAL_PID"
        return
    fi
    for name in android.hardware.usb-service.qti vendor.usb-hal android.hardware.usb-service; do
        if command -v pidof >/dev/null 2>&1; then
            pidof "$name" 2>/dev/null | awk '{print $1; exit}' && return
        fi
    done
    ps -A 2>/dev/null | awk '/android\.hardware\.usb|vendor\.usb/ {print $2; exit}'
}

resolve_strace_bin() {
    if command -v strace >/dev/null 2>&1; then
        command -v strace
        return
    fi
    for candidate in /data/local/tmp/strace /system/bin/strace /vendor/bin/strace; do
        if [ -x "$candidate" ]; then
            echo "$candidate"
            return
        fi
    done
}

snapshot_sysfs() {
    dest="$1"
    for root in /sys/class/typec /sys/class/usb_role /sys/class/power_supply /sys/bus/typec /sys/class/regulator; do
        [ -d "$root" ] || continue
        safe="$(echo "$root" | sed 's#^/##; s#/#_#g')"
        find "$root" -maxdepth 3 -type f 2>/dev/null | while IFS= read -r file; do
            rel="$(echo "$file" | sed 's#^/##; s#/#_#g')"
            out="$dest/${rel}.txt"
            head -c 4096 "$file" >"$out" 2>/dev/null || true
        done
        find "$root" -maxdepth 3 -type l -o -type d 2>/dev/null >"$dest/${safe}.tree" || true
    done
}

hash_artifacts() {
    if command -v sha256sum >/dev/null 2>&1; then
        find "$BUNDLE" -type f ! -name manifest.yaml -print | sort | while IFS= read -r file; do
            sha256sum "$file" | sed "s#$BUNDLE/##"
        done
    else
        echo "sha256sum unavailable"
    fi
}

USB_HAL_PID="$(resolve_usb_hal_pid || true)"
USB_HAL_EXE="unresolved"
if [ -n "$USB_HAL_PID" ]; then
    USB_HAL_EXE="$(readlink -f "/proc/$USB_HAL_PID/exe" 2>/dev/null || echo unresolved)"
fi
STRACE_BIN="$(resolve_strace_bin || true)"
STRACE_VERSION="unavailable"
if [ -n "$STRACE_BIN" ]; then
    STRACE_VERSION="$("$STRACE_BIN" -V 2>/dev/null | sed -n '1p' || echo unavailable)"
fi

cat >"$BUNDLE/manifest.yaml" <<EOF
capture_id: "$CAPTURE_ID"
scenario: "$SCENARIO"
phone: "$PHONE"
seq: "$SEQ"
operator: "${OPERATOR:-unknown}"
host: "$(hostname 2>/dev/null || getprop ro.product.device 2>/dev/null || echo unknown)"
control_path: "${CONTROL_PATH:-unknown}"
start_wallclock_utc: "$STAMP"
usb_hal_pid: "${USB_HAL_PID:-unresolved}"
usb_hal_exe: "$USB_HAL_EXE"
strace_path: "${STRACE_BIN:-unavailable}"
strace_version: "$STRACE_VERSION"
dry_run: "$DRY_RUN"
duration_s: "$DURATION"
bundle_root: "$BUNDLE"
EOF

if [ "$DRY_RUN" -eq 1 ]; then
    write_marker "PRECHECK"
    write_marker "DRY_RUN_DONE"
    {
        echo "artifact_hashes:"
        hash_artifacts | sed 's/^/  - /'
    } >>"$BUNDLE/manifest.yaml"
    echo "$BUNDLE"
    exit 0
fi

[ -n "$USB_HAL_PID" ] || die "could not resolve USB HAL PID; pass --usb-hal-pid"

write_marker "PRE_${SCENARIO}"
snapshot_sysfs "$RAW/sysfs.pre"
dumpsys usb >"$RAW/dumpsys-usb.pre.txt" 2>&1 || true

LOGCAT_PID=""
if command -v logcat >/dev/null 2>&1; then
    logcat -c >/dev/null 2>&1 || true
    logcat -b all -v threadtime >"$RAW/logcat.log" 2>&1 &
    LOGCAT_PID="$!"
fi

STRACE_PID=""
if [ -n "$STRACE_BIN" ]; then
    "$STRACE_BIN" -ff -ttt -T -y -yy -s 256 \
        -e trace=%file,%desc,%network,%ipc,ioctl,futex,nanosleep,poll,ppoll,epoll_wait,epoll_pwait,select,pselect6,clock_nanosleep,prctl,setpriority,sched_yield \
        -p "$USB_HAL_PID" -o "$RAW/strace.log" 2>"$RAW/strace.attach.log" &
    STRACE_PID="$!"
else
    : >"$RAW/strace.log"
    echo "strace unavailable on target" >"$RAW/strace.attach.log"
fi

write_marker "START_${SCENARIO}"
sleep "$DURATION"
write_marker "END_${SCENARIO}"

if [ -n "$STRACE_PID" ]; then
    kill "$STRACE_PID" >/dev/null 2>&1 || true
    wait "$STRACE_PID" >/dev/null 2>&1 || true
    if [ -f "$RAW/strace.log.$USB_HAL_PID" ] && [ ! -f "$RAW/strace.log" ]; then
        cp "$RAW/strace.log.$USB_HAL_PID" "$RAW/strace.log"
    fi
fi

if [ -n "$LOGCAT_PID" ]; then
    kill "$LOGCAT_PID" >/dev/null 2>&1 || true
    wait "$LOGCAT_PID" >/dev/null 2>&1 || true
fi

dmesg --time-format=iso >"$RAW/dmesg.log" 2>&1 || dmesg >"$RAW/dmesg.log" 2>&1 || true
dumpsys usb >"$RAW/dumpsys-usb.post.txt" 2>&1 || true
snapshot_sysfs "$RAW/sysfs.post"

{
    echo "artifact_hashes:"
    hash_artifacts | sed 's/^/  - /'
} >>"$BUNDLE/manifest.yaml"

echo "$BUNDLE"
