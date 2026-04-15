#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro init_boot write preflight
# @ref LLP 0106#phase-6-post-recovery-hardening — persistent init_boot writes need a concrete safety gate that proves rescue assets and review state exist locally
# @ref LLP 0107#hard-rule — reserve hardware must not take persistent init_boot risk until the rescue path has been exercised on other hardware
# @ref LLP 0109#phase-4-persistence-gate — the silver unit stays closed to init_boot persistence until the fleet and rescue gates are explicitly satisfied
# @ref LLP 0111#13-the-write-gate-now-has-a-reviewable-manifest-surface — write intent and rescue assumptions must be explicit, reviewable inputs rather than ambient shell state

set -euo pipefail

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
MANIFEST_PARSE_TMP=""

cleanup() {
    if [ -n "$MANIFEST_PARSE_TMP" ] && [ -f "$MANIFEST_PARSE_TMP" ]; then
        rm -f "$MANIFEST_PARSE_TMP"
    fi
}

trap cleanup EXIT

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/preflight-nothing-phone-init-boot-write.sh [--manifest /path/to/operator-manifest.env] [--probe-image /path/to/probe.img]

This is a dry-run gate for future experiment-tier init_boot writes.
It never reboots, flashes, or writes any partition.

The preferred path is to supply one explicit manifest file:

  ./scripts/preflight-nothing-phone-init-boot-write.sh \
    --manifest ~/nothing-phone-init-boot-experiment-tier.env

Manifest entries use KEY=VALUE lines with optional shell-style quoting.
Supported keys include:

  DEVICE_RISK_TIER=experiment
  ANDROID_SERIAL=<target-serial>
  EXPECTED_PRODUCT=FroggerPro
  EXPECTED_LIVE_BUILD_FINGERPRINT='Nothing/FroggerPro/.../2601281407:user/release-keys'
  PROBE_IMAGE=/home/<user>/expose-build/images/init_boot-expose-buildid-probe-footer-aware.img
  TARGET_SLOT=b
  TARGET_PARTITION=init_boot_b
  WRITE_ACTION='fastboot flash init_boot_b /home/<user>/expose-build/images/init_boot-expose-buildid-probe-footer-aware.img'
  RESCUE_RUNBOOK=docs/nothing-phone-4a-pro-windows-unbrick.md
  RESCUE_VALIDATION_RECORD=llp/0109-nothing-phone-4a-pro-windows-read-only-validation.research.md
  RESCUE_VALIDATION_STATUS=read-only-complete
  RESCUE_RESTORE_TARGET_BUILD='Nothing/FroggerPro/.../2601281407:user/release-keys'
  RESCUE_STAGED_STOCK_FINGERPRINT='Nothing/FroggerPro/.../2603231635:user/release-keys'
  RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE=yes
  REDUNDANCY_READY=yes
  STOCK_RESTORE_SET_REVIEWED=yes
  WRITE_PLAN_REVIEWED=yes
  ALLOW_ADJACENT_STOCK_SET=yes   # optional; default is exact stock-footer match only

Environment variables still work, but a missing manifest keeps the result blocked.

The script writes a timestamped summary under:

  ~/expose-build/firmware/nothing-4a-pro/init-boot-write-preflight/<timestamp>/
EOF
}

require_file() {
    if [ ! -f "$1" ]; then
        return 1
    fi
}

trim_cr() {
    tr -d '\r'
}

expand_home_path() {
    case "$1" in
        "~")
            printf '%s\n' "$HOME"
            ;;
        "~/"*)
            printf '%s/%s\n' "$HOME" "${1#~/}"
            ;;
        *)
            printf '%s\n' "$1"
            ;;
    esac
}

resolve_repo_path() {
    local path="$1"

    path="$(expand_home_path "$path")"

    if [ -z "$path" ]; then
        return 1
    fi

    case "$path" in
        /*)
            printf '%s\n' "$path"
            ;;
        *)
            printf '%s\n' "$REPO_ROOT/$path"
            ;;
    esac
}

parse_assignment_manifest() {
    local manifest_path="$1"
    local output_path="$2"

    python3 - "$manifest_path" >"$output_path" <<'PY'
import pathlib
import re
import shlex
import sys

allowed = {
    "ALLOW_ADJACENT_STOCK_SET",
    "ANDROID_SERIAL",
    "ARCHIVE_ROOT",
    "AVBTOOL_PY",
    "DEVICE_RISK_TIER",
    "EXPECTED_LIVE_BUILD_FINGERPRINT",
    "EXPECTED_PRODUCT",
    "EXPOSE_BUILD_ROOT",
    "KNOWN_GOOD_RESERVE_SERIALS",
    "PROBE_IMAGE",
    "PROBE_SUMMARY_FILE",
    "REDUNDANCY_READY",
    "RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE",
    "RESCUE_RESTORE_TARGET_BUILD",
    "RESCUE_RUNBOOK",
    "RESCUE_STAGED_STOCK_FINGERPRINT",
    "RESCUE_VALIDATION_RECORD",
    "RESCUE_VALIDATION_STATUS",
    "SERVICE_ARCHIVE",
    "STOCK_ARCHIVE_ZIP",
    "STOCK_INIT_BOOT_IMAGE",
    "STOCK_RESTORE_SET_REVIEWED",
    "TARGET_PARTITION",
    "TARGET_SLOT",
    "WRITE_ACTION",
    "WRITE_PLAN_REVIEWED",
}

path = pathlib.Path(sys.argv[1])
if not path.is_file():
    print(f"manifest file missing: {path}", file=sys.stderr)
    sys.exit(1)

for lineno, raw_line in enumerate(path.read_text().splitlines(), start=1):
    line = raw_line.strip()
    if not line or line.startswith("#"):
        continue
    if "=" not in line:
        print(f"{path}:{lineno}: expected KEY=VALUE", file=sys.stderr)
        sys.exit(1)

    key, value = line.split("=", 1)
    key = key.strip()
    value = value.strip()

    if not re.fullmatch(r"[A-Z0-9_]+", key):
        print(f"{path}:{lineno}: invalid key '{key}'", file=sys.stderr)
        sys.exit(1)
    if key not in allowed:
        print(f"{path}:{lineno}: unsupported key '{key}'", file=sys.stderr)
        sys.exit(1)

    if value:
        try:
            parts = shlex.split(value, posix=True)
        except ValueError as exc:
            print(f"{path}:{lineno}: {exc}", file=sys.stderr)
            sys.exit(1)
        if len(parts) != 1:
            print(f"{path}:{lineno}: value must resolve to exactly one token", file=sys.stderr)
            sys.exit(1)
        value = parts[0]
    else:
        value = ""

    sys.stdout.write(f"{key}\t{value}\n")
PY
}

apply_manifest_pair() {
    local key="$1"
    local value="$2"

    case "$key" in
        EXPOSE_BUILD_ROOT)
            EXPOSE_BUILD_ROOT="$(expand_home_path "$value")"
            ;;
        ARCHIVE_ROOT)
            ARCHIVE_ROOT="$(expand_home_path "$value")"
            ;;
        STOCK_INIT_BOOT_IMAGE)
            STOCK_INIT_BOOT_IMAGE="$(expand_home_path "$value")"
            ;;
        STOCK_ARCHIVE_ZIP)
            STOCK_ARCHIVE_ZIP="$(expand_home_path "$value")"
            ;;
        SERVICE_ARCHIVE)
            SERVICE_ARCHIVE="$(expand_home_path "$value")"
            ;;
        PROBE_IMAGE)
            PROBE_IMAGE="$(expand_home_path "$value")"
            ;;
        PROBE_SUMMARY_FILE)
            PROBE_SUMMARY_FILE="$(expand_home_path "$value")"
            ;;
        AVBTOOL_PY)
            AVBTOOL_PY="$(expand_home_path "$value")"
            ;;
        EXPECTED_PRODUCT)
            EXPECTED_PRODUCT="$value"
            ;;
        EXPECTED_LIVE_BUILD_FINGERPRINT)
            EXPECTED_LIVE_BUILD_FINGERPRINT="$value"
            ;;
        KNOWN_GOOD_RESERVE_SERIALS)
            KNOWN_GOOD_RESERVE_SERIALS="$value"
            ;;
        DEVICE_RISK_TIER)
            DEVICE_RISK_TIER="$value"
            ;;
        RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE)
            RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE="$value"
            ;;
        REDUNDANCY_READY)
            REDUNDANCY_READY="$value"
            ;;
        STOCK_RESTORE_SET_REVIEWED)
            STOCK_RESTORE_SET_REVIEWED="$value"
            ;;
        WRITE_PLAN_REVIEWED)
            WRITE_PLAN_REVIEWED="$value"
            ;;
        ALLOW_ADJACENT_STOCK_SET)
            ALLOW_ADJACENT_STOCK_SET="$value"
            ;;
        ANDROID_SERIAL)
            ADB_SERIAL="$value"
            ;;
        TARGET_SLOT)
            TARGET_SLOT="$value"
            ;;
        TARGET_PARTITION)
            TARGET_PARTITION="$value"
            ;;
        WRITE_ACTION)
            WRITE_ACTION="$value"
            ;;
        RESCUE_RUNBOOK)
            RESCUE_RUNBOOK="$value"
            ;;
        RESCUE_VALIDATION_RECORD)
            RESCUE_VALIDATION_RECORD="$value"
            ;;
        RESCUE_VALIDATION_STATUS)
            RESCUE_VALIDATION_STATUS="$value"
            ;;
        RESCUE_RESTORE_TARGET_BUILD)
            RESCUE_RESTORE_TARGET_BUILD="$value"
            ;;
        RESCUE_STAGED_STOCK_FINGERPRINT)
            RESCUE_STAGED_STOCK_FINGERPRINT="$value"
            ;;
        *)
            echo "ERROR: unsupported manifest key after parse: $key" >&2
            exit 1
            ;;
    esac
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

summary_default_for_image() {
    local image_path="$1"
    local summary_path="${image_path%.img}.summary.txt"

    if [ "$summary_path" = "$image_path" ]; then
        summary_path="${image_path}.summary.txt"
    fi

    printf '%s\n' "$summary_path"
}

ensure_avbtool() {
    if command -v avbtool >/dev/null 2>&1; then
        AVBTOOL=(avbtool)
        AVBTOOL_SOURCE="command:avbtool"
        return
    fi

    if [ -f "$AVBTOOL_PY" ]; then
        AVBTOOL=(python3 "$AVBTOOL_PY")
        AVBTOOL_SOURCE="$AVBTOOL_PY"
        return
    fi

    AVBTOOL=()
    AVBTOOL_SOURCE="missing"
}

adb_cmd() {
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

adb_device_count() {
    adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { count += 1 } END { print count + 0 }'
}

adb_shell_trimmed() {
    adb_cmd shell "$1" 2>/dev/null | trim_cr
}

append_blocker() {
    local blocker="$1"
    BLOCKERS+=("$blocker")
    printf '%s\n' "$blocker" >>"$BLOCKERS_FILE"
}

join_lines() {
    local file="$1"
    if [ ! -s "$file" ]; then
        printf '\n'
        return
    fi

    paste -sd'|' "$file"
    printf '\n'
}

is_blocked_reserve_serial() {
    local serial="$1"
    local blocked

    for blocked in $KNOWN_GOOD_RESERVE_SERIALS; do
        if [ "$serial" = "$blocked" ]; then
            return 0
        fi
    done

    return 1
}

write_action_mentions_target_partition() {
    local target_partition="$1"
    local write_action="$2"

    case "$write_action" in
        *"fastboot flash $target_partition "*|*"fastboot flash $target_partition")
            return 0
            ;;
    esac

    return 1
}

write_action_mentions_probe_image() {
    local probe_image="$1"
    local write_action="$2"

    case "$write_action" in
        *"$probe_image"*)
            return 0
            ;;
    esac

    return 1
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
ARCHIVE_ROOT="${ARCHIVE_ROOT:-}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-}"
STOCK_ARCHIVE_ZIP="${STOCK_ARCHIVE_ZIP:-}"
SERVICE_ARCHIVE="${SERVICE_ARCHIVE:-}"
PROBE_IMAGE="${PROBE_IMAGE:-}"
PROBE_SUMMARY_FILE="${PROBE_SUMMARY_FILE:-}"
AVBTOOL_PY="${AVBTOOL_PY:-}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-FroggerPro}"
EXPECTED_LIVE_BUILD_FINGERPRINT="${EXPECTED_LIVE_BUILD_FINGERPRINT:-}"
KNOWN_GOOD_RESERVE_SERIALS="${KNOWN_GOOD_RESERVE_SERIALS:-00339362A000940}"
DEVICE_RISK_TIER="${DEVICE_RISK_TIER:-unknown}"
RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE="${RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE:-no}"
REDUNDANCY_READY="${REDUNDANCY_READY:-no}"
STOCK_RESTORE_SET_REVIEWED="${STOCK_RESTORE_SET_REVIEWED:-no}"
WRITE_PLAN_REVIEWED="${WRITE_PLAN_REVIEWED:-no}"
ALLOW_ADJACENT_STOCK_SET="${ALLOW_ADJACENT_STOCK_SET:-no}"
ADB_SERIAL="${ANDROID_SERIAL:-}"
TARGET_SLOT="${TARGET_SLOT:-}"
TARGET_PARTITION="${TARGET_PARTITION:-}"
WRITE_ACTION="${WRITE_ACTION:-}"
RESCUE_RUNBOOK="${RESCUE_RUNBOOK:-docs/nothing-phone-4a-pro-windows-unbrick.md}"
RESCUE_VALIDATION_RECORD="${RESCUE_VALIDATION_RECORD:-llp/0109-nothing-phone-4a-pro-windows-read-only-validation.research.md}"
RESCUE_VALIDATION_STATUS="${RESCUE_VALIDATION_STATUS:-unknown}"
RESCUE_RESTORE_TARGET_BUILD="${RESCUE_RESTORE_TARGET_BUILD:-}"
RESCUE_STAGED_STOCK_FINGERPRINT="${RESCUE_STAGED_STOCK_FINGERPRINT:-}"
MANIFEST_FILE="${INIT_BOOT_WRITE_MANIFEST:-}"
PROBE_IMAGE_OVERRIDE=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --manifest|--operator-manifest)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: $1 requires a path" >&2
                exit 1
            fi
            MANIFEST_FILE="$2"
            shift 2
            ;;
        --probe-image)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --probe-image requires a path" >&2
                exit 1
            fi
            PROBE_IMAGE_OVERRIDE="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown option: $1" >&2
            usage
            exit 1
            ;;
    esac
done

if [ -n "$MANIFEST_FILE" ]; then
    MANIFEST_FILE="$(expand_home_path "$MANIFEST_FILE")"
    MANIFEST_PARSE_TMP="$(mktemp "${TMPDIR:-/tmp}/nothing-initboot-manifest.XXXXXX")"
    parse_assignment_manifest "$MANIFEST_FILE" "$MANIFEST_PARSE_TMP"
    while IFS=$'\t' read -r key value; do
        apply_manifest_pair "$key" "$value"
    done <"$MANIFEST_PARSE_TMP"
fi

EXPOSE_BUILD_ROOT="$(expand_home_path "$EXPOSE_BUILD_ROOT")"
if [ -n "$ARCHIVE_ROOT" ]; then
    ARCHIVE_ROOT="$(expand_home_path "$ARCHIVE_ROOT")"
fi
if [ -n "$STOCK_INIT_BOOT_IMAGE" ]; then
    STOCK_INIT_BOOT_IMAGE="$(expand_home_path "$STOCK_INIT_BOOT_IMAGE")"
fi
if [ -n "$STOCK_ARCHIVE_ZIP" ]; then
    STOCK_ARCHIVE_ZIP="$(expand_home_path "$STOCK_ARCHIVE_ZIP")"
fi
if [ -n "$SERVICE_ARCHIVE" ]; then
    SERVICE_ARCHIVE="$(expand_home_path "$SERVICE_ARCHIVE")"
fi
if [ -n "$PROBE_IMAGE" ]; then
    PROBE_IMAGE="$(expand_home_path "$PROBE_IMAGE")"
fi
if [ -n "$PROBE_SUMMARY_FILE" ]; then
    PROBE_SUMMARY_FILE="$(expand_home_path "$PROBE_SUMMARY_FILE")"
fi
if [ -n "$AVBTOOL_PY" ]; then
    AVBTOOL_PY="$(expand_home_path "$AVBTOOL_PY")"
fi

: "${ARCHIVE_ROOT:=$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635}"
: "${STOCK_INIT_BOOT_IMAGE:=$ARCHIVE_ROOT/image-boot/init_boot.img}"
: "${STOCK_ARCHIVE_ZIP:=$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/source-archives/FroggerPro_B4.1-260323-1635.zip}"
: "${SERVICE_ARCHIVE:=$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/source-archives/Nothing Phone (4a) Pro (A069P) (FroggerPro) 25111Pro [Nothing OS4.1 Android 16] Unbrick Firmware & FRP Reset File [20260204_221542]_Filewale.com.rar}"
: "${AVBTOOL_PY:=$EXPOSE_BUILD_ROOT/tools/avbtool.py}"

if [ -z "$PROBE_IMAGE" ]; then
    PROBE_IMAGE="$EXPOSE_BUILD_ROOT/images/init_boot-expose-buildid-probe-footer-aware.img"
fi

if [ -n "$PROBE_IMAGE_OVERRIDE" ]; then
    PROBE_IMAGE="$(expand_home_path "$PROBE_IMAGE_OVERRIDE")"
fi

if [ -z "$PROBE_SUMMARY_FILE" ]; then
    PROBE_SUMMARY_FILE="$(summary_default_for_image "$PROBE_IMAGE")"
fi

OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/init-boot-write-preflight"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
BLOCKERS_FILE="$OUTPUT_DIR/blockers.txt"
STOCK_AVB_INFO_FILE="$OUTPUT_DIR/staged-stock-init-boot-avb.txt"
PROBE_AVB_INFO_FILE="$OUTPUT_DIR/probe-init-boot-avb.txt"
LIVE_GETPROP_FILE="$OUTPUT_DIR/live-getprop.txt"

mkdir -p "$OUTPUT_DIR"
: >"$BLOCKERS_FILE"

BLOCKERS=()

if [ -z "$MANIFEST_FILE" ]; then
    append_blocker "operator manifest not provided; use --manifest /path/to/nothing-phone-init-boot-experiment-tier.env"
fi

if [ -z "$EXPECTED_LIVE_BUILD_FINGERPRINT" ]; then
    append_blocker "expected live build fingerprint is not set"
fi

EXPECTED_TARGET_PARTITION=""
if [ "$TARGET_SLOT" != "a" ] && [ "$TARGET_SLOT" != "b" ]; then
    append_blocker "target slot is '$TARGET_SLOT'; expected 'a' or 'b'"
else
    EXPECTED_TARGET_PARTITION="init_boot_$TARGET_SLOT"
    if [ "$TARGET_PARTITION" != "$EXPECTED_TARGET_PARTITION" ]; then
        append_blocker "target partition is '$TARGET_PARTITION'; expected '$EXPECTED_TARGET_PARTITION' for slot '$TARGET_SLOT'"
    fi
fi

WRITE_ACTION_TARGET_MATCH="unknown"
WRITE_ACTION_PROBE_IMAGE_MATCH="unknown"
if [ -z "$WRITE_ACTION" ]; then
    append_blocker "write action is not set"
else
    if [ -n "$TARGET_PARTITION" ]; then
        if write_action_mentions_target_partition "$TARGET_PARTITION" "$WRITE_ACTION"; then
            WRITE_ACTION_TARGET_MATCH="yes"
        else
            WRITE_ACTION_TARGET_MATCH="no"
            append_blocker "write action does not name 'fastboot flash $TARGET_PARTITION': $WRITE_ACTION"
        fi
    fi

    if [ -n "$PROBE_IMAGE" ]; then
        if write_action_mentions_probe_image "$PROBE_IMAGE" "$WRITE_ACTION"; then
            WRITE_ACTION_PROBE_IMAGE_MATCH="yes"
        else
            WRITE_ACTION_PROBE_IMAGE_MATCH="no"
            append_blocker "write action does not reference probe image path: $PROBE_IMAGE"
        fi
    fi
fi

RESCUE_RUNBOOK_RESOLVED=""
if [ -z "$RESCUE_RUNBOOK" ]; then
    append_blocker "rescue runbook path is not set"
else
    RESCUE_RUNBOOK_RESOLVED="$(resolve_repo_path "$RESCUE_RUNBOOK")"
    if [ ! -f "$RESCUE_RUNBOOK_RESOLVED" ]; then
        append_blocker "rescue runbook is missing: $RESCUE_RUNBOOK_RESOLVED"
    fi
fi

RESCUE_VALIDATION_RECORD_RESOLVED=""
if [ -z "$RESCUE_VALIDATION_RECORD" ]; then
    append_blocker "rescue validation record path is not set"
else
    RESCUE_VALIDATION_RECORD_RESOLVED="$(resolve_repo_path "$RESCUE_VALIDATION_RECORD")"
    if [ ! -f "$RESCUE_VALIDATION_RECORD_RESOLVED" ]; then
        append_blocker "rescue validation record is missing: $RESCUE_VALIDATION_RECORD_RESOLVED"
    fi
fi

if [ "$RESCUE_VALIDATION_STATUS" != "read-only-complete" ]; then
    append_blocker "rescue validation status is '$RESCUE_VALIDATION_STATUS'; expected 'read-only-complete'"
fi

if [ -z "$RESCUE_RESTORE_TARGET_BUILD" ]; then
    append_blocker "rescue restore target build is not set"
fi

if [ -z "$RESCUE_STAGED_STOCK_FINGERPRINT" ]; then
    append_blocker "rescue staged stock fingerprint is not set"
fi

ensure_avbtool

HOST_AVBTOOL_READY="no"
if [ "${#AVBTOOL[@]}" -gt 0 ]; then
    HOST_AVBTOOL_READY="yes"
else
    append_blocker "avbtool is unavailable; stage avbtool.py under ~/expose-build/tools or install avbtool on PATH"
fi

STOCK_INIT_BOOT_PRESENT="no"
STOCK_INIT_BOOT_FINGERPRINT=""
STOCK_INIT_BOOT_PARTITION_SIZE=""
if require_file "$STOCK_INIT_BOOT_IMAGE"; then
    STOCK_INIT_BOOT_PRESENT="yes"
else
    append_blocker "staged stock init_boot image missing: $STOCK_INIT_BOOT_IMAGE"
fi

if [ "$STOCK_INIT_BOOT_PRESENT" = "yes" ] && [ "$HOST_AVBTOOL_READY" = "yes" ]; then
    if "${AVBTOOL[@]}" info_image --image "$STOCK_INIT_BOOT_IMAGE" >"$STOCK_AVB_INFO_FILE" 2>"$OUTPUT_DIR/staged-stock-init-boot-avb.stderr"; then
        STOCK_INIT_BOOT_FINGERPRINT="$(parse_avb_prop "com.android.build.init_boot.fingerprint" "$STOCK_AVB_INFO_FILE")"
        STOCK_INIT_BOOT_PARTITION_SIZE="$(parse_avb_value "Image size" "$STOCK_AVB_INFO_FILE" | awk '{ print $1 }')"
    else
        append_blocker "could not parse staged stock init_boot AVB footer: $STOCK_INIT_BOOT_IMAGE"
    fi
fi

RESCUE_STAGED_STOCK_MATCH="unknown"
if [ -n "$RESCUE_STAGED_STOCK_FINGERPRINT" ] && [ -n "$STOCK_INIT_BOOT_FINGERPRINT" ]; then
    if [ "$RESCUE_STAGED_STOCK_FINGERPRINT" = "$STOCK_INIT_BOOT_FINGERPRINT" ]; then
        RESCUE_STAGED_STOCK_MATCH="yes"
    else
        RESCUE_STAGED_STOCK_MATCH="no"
        append_blocker "rescue staged stock fingerprint does not match the staged stock init_boot footer"
    fi
fi

STOCK_ARCHIVE_PRESENT="no"
if require_file "$STOCK_ARCHIVE_ZIP"; then
    STOCK_ARCHIVE_PRESENT="yes"
else
    append_blocker "staged same-device stock archive missing: $STOCK_ARCHIVE_ZIP"
fi

SERVICE_ARCHIVE_PRESENT="no"
if require_file "$SERVICE_ARCHIVE"; then
    SERVICE_ARCHIVE_PRESENT="yes"
else
    append_blocker "staged Nothing service archive missing: $SERVICE_ARCHIVE"
fi

PROBE_IMAGE_PRESENT="no"
PROBE_IMAGE_AVB_READY="no"
PROBE_IMAGE_PARTITION_NAME=""
PROBE_IMAGE_ORIGINAL_SIZE=""
PROBE_IMAGE_SUMMARY_PRESENT="no"
PROBE_IMAGE_SUMMARY_AVB_FOOTER="unknown"
if require_file "$PROBE_IMAGE"; then
    PROBE_IMAGE_PRESENT="yes"
else
    append_blocker "probe image missing: $PROBE_IMAGE"
fi

if [ "$PROBE_IMAGE_PRESENT" = "yes" ] && [ "$HOST_AVBTOOL_READY" = "yes" ]; then
    if "${AVBTOOL[@]}" info_image --image "$PROBE_IMAGE" >"$PROBE_AVB_INFO_FILE" 2>"$OUTPUT_DIR/probe-init-boot-avb.stderr"; then
        PROBE_IMAGE_AVB_READY="yes"
        PROBE_IMAGE_PARTITION_NAME="$(sed -n 's/^      Partition Name: *//p' "$PROBE_AVB_INFO_FILE" | head -1)"
        PROBE_IMAGE_ORIGINAL_SIZE="$(parse_avb_value "Original image size" "$PROBE_AVB_INFO_FILE" | awk '{ print $1 }')"
    else
        append_blocker "probe image AVB footer could not be parsed: $PROBE_IMAGE"
    fi
fi

if [ "$PROBE_IMAGE_AVB_READY" = "yes" ] && [ "$PROBE_IMAGE_PARTITION_NAME" != "init_boot" ]; then
    append_blocker "probe image partition name is '$PROBE_IMAGE_PARTITION_NAME'; expected init_boot"
fi

if require_file "$PROBE_SUMMARY_FILE"; then
    PROBE_IMAGE_SUMMARY_PRESENT="yes"
    PROBE_IMAGE_SUMMARY_AVB_FOOTER="$(awk -F= '$1 == "avb_footer_preserved" { print $2; exit }' "$PROBE_SUMMARY_FILE")"
else
    PROBE_IMAGE_SUMMARY_AVB_FOOTER="missing"
fi

if [ "$PROBE_IMAGE_SUMMARY_AVB_FOOTER" != "yes" ]; then
    append_blocker "probe image summary does not confirm avb_footer_preserved=yes: $PROBE_SUMMARY_FILE"
fi

if [ "$DEVICE_RISK_TIER" != "experiment" ]; then
    append_blocker "operator did not confirm experiment-tier hardware (DEVICE_RISK_TIER=experiment)"
fi

if [ "$RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE" != "yes" ]; then
    append_blocker "rescue path has not been asserted as exercised on other hardware"
fi

if [ "$REDUNDANCY_READY" != "yes" ]; then
    append_blocker "fleet redundancy has not been asserted as ready for persistent init_boot risk"
fi

if [ "$STOCK_RESTORE_SET_REVIEWED" != "yes" ]; then
    append_blocker "coherent stock restore set has not been asserted as reviewed"
fi

if [ "$WRITE_PLAN_REVIEWED" != "yes" ]; then
    append_blocker "write plan and slot target have not been asserted as reviewed"
fi

LIVE_CAPTURE="no"
LIVE_CAPTURE_REASON="adb-unavailable"
LIVE_SERIAL=""
LIVE_PRODUCT=""
LIVE_BUILD_FINGERPRINT=""
LIVE_BOOTIMAGE_FINGERPRINT=""
LIVE_BOOTIMAGE_DEVICE_STATE=""
LIVE_NOTHING_VERSION_ID=""
LIVE_RESERVE_SERIAL_MATCH="no"
LIVE_STAGED_STOCK_MATCH="unknown"
LIVE_EXPECTED_BUILD_MATCH="unknown"
LIVE_RESCUE_TARGET_BUILD_MATCH="unknown"

if command -v adb >/dev/null 2>&1; then
    LIVE_CAPTURE_REASON="device-unreachable"

    if [ -z "$ADB_SERIAL" ] && [ "$(adb_device_count)" -gt 1 ]; then
        LIVE_CAPTURE_REASON="multiple-adb-devices-set-ANDROID_SERIAL"
        append_blocker "multiple adb devices detected; set ANDROID_SERIAL to the intended target"
    else
        if adb_cmd get-state >/dev/null 2>&1; then
            LIVE_CAPTURE="yes"
            LIVE_CAPTURE_REASON="captured"
            LIVE_SERIAL="$(adb_cmd get-serialno 2>/dev/null | trim_cr)"
            LIVE_PRODUCT="$(adb_shell_trimmed 'getprop ro.product.device')"
            LIVE_BUILD_FINGERPRINT="$(adb_shell_trimmed 'getprop ro.build.fingerprint')"
            LIVE_BOOTIMAGE_FINGERPRINT="$(adb_shell_trimmed 'getprop ro.bootimage.build.fingerprint')"
            LIVE_BOOTIMAGE_DEVICE_STATE="$(adb_shell_trimmed 'getprop ro.boot.vbmeta.device_state')"
            LIVE_NOTHING_VERSION_ID="$(adb_shell_trimmed 'getprop ro.nothing.version.id')"
            adb_cmd shell getprop 2>/dev/null | trim_cr >"$LIVE_GETPROP_FILE"

            if [ "$LIVE_PRODUCT" != "$EXPECTED_PRODUCT" ]; then
                append_blocker "connected adb product is '$LIVE_PRODUCT'; expected '$EXPECTED_PRODUCT'"
            fi

            if is_blocked_reserve_serial "$LIVE_SERIAL"; then
                LIVE_RESERVE_SERIAL_MATCH="yes"
                append_blocker "connected serial $LIVE_SERIAL is listed as known-good reserve hardware"
            fi

            if [ "$LIVE_BOOTIMAGE_DEVICE_STATE" != "unlocked" ]; then
                append_blocker "connected device state is '$LIVE_BOOTIMAGE_DEVICE_STATE'; expected unlocked before any persistent write"
            fi

            if [ -n "$STOCK_INIT_BOOT_FINGERPRINT" ] && [ -n "$LIVE_BOOTIMAGE_FINGERPRINT" ]; then
                if [ "$STOCK_INIT_BOOT_FINGERPRINT" = "$LIVE_BOOTIMAGE_FINGERPRINT" ]; then
                    LIVE_STAGED_STOCK_MATCH="yes"
                else
                    LIVE_STAGED_STOCK_MATCH="no"
                    if [ "$ALLOW_ADJACENT_STOCK_SET" != "yes" ]; then
                        append_blocker "staged stock init_boot footer fingerprint does not match live bootimage fingerprint"
                    fi
                fi
            fi

            if [ -n "$EXPECTED_LIVE_BUILD_FINGERPRINT" ]; then
                if [ "$EXPECTED_LIVE_BUILD_FINGERPRINT" = "$LIVE_BUILD_FINGERPRINT" ]; then
                    LIVE_EXPECTED_BUILD_MATCH="yes"
                else
                    LIVE_EXPECTED_BUILD_MATCH="no"
                    append_blocker "expected live build fingerprint does not match the connected device"
                fi
            fi

            if [ -n "$RESCUE_RESTORE_TARGET_BUILD" ]; then
                if [ "$RESCUE_RESTORE_TARGET_BUILD" = "$LIVE_BUILD_FINGERPRINT" ]; then
                    LIVE_RESCUE_TARGET_BUILD_MATCH="yes"
                else
                    LIVE_RESCUE_TARGET_BUILD_MATCH="no"
                    if [ "$ALLOW_ADJACENT_STOCK_SET" != "yes" ]; then
                        append_blocker "rescue restore target build does not match the connected device build and ALLOW_ADJACENT_STOCK_SET is not yes"
                    fi
                fi
            fi
        else
            append_blocker "target device is not reachable over adb for preflight"
        fi
    fi
else
    append_blocker "adb is unavailable; target-device preflight could not run"
fi

STATUS="ready"
if [ "${#BLOCKERS[@]}" -gt 0 ]; then
    STATUS="blocked"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "status=$STATUS"
    echo "output_dir=$OUTPUT_DIR"
    echo "manifest_file=$MANIFEST_FILE"
    echo "expected_product=$EXPECTED_PRODUCT"
    echo "expected_live_build_fingerprint=$EXPECTED_LIVE_BUILD_FINGERPRINT"
    echo "target_slot=$TARGET_SLOT"
    echo "expected_target_partition=$EXPECTED_TARGET_PARTITION"
    echo "target_partition=$TARGET_PARTITION"
    echo "write_action=$WRITE_ACTION"
    echo "write_action_matches_target_partition=$WRITE_ACTION_TARGET_MATCH"
    echo "write_action_matches_probe_image=$WRITE_ACTION_PROBE_IMAGE_MATCH"
    echo "probe_image=$PROBE_IMAGE"
    echo "probe_image_present=$PROBE_IMAGE_PRESENT"
    echo "probe_image_summary_file=$PROBE_SUMMARY_FILE"
    echo "probe_image_summary_present=$PROBE_IMAGE_SUMMARY_PRESENT"
    echo "probe_image_summary_avb_footer_preserved=$PROBE_IMAGE_SUMMARY_AVB_FOOTER"
    echo "probe_image_avb_ready=$PROBE_IMAGE_AVB_READY"
    echo "probe_image_partition_name=$PROBE_IMAGE_PARTITION_NAME"
    echo "probe_image_original_image_size=$PROBE_IMAGE_ORIGINAL_SIZE"
    echo "stock_init_boot_image=$STOCK_INIT_BOOT_IMAGE"
    echo "stock_init_boot_present=$STOCK_INIT_BOOT_PRESENT"
    echo "stock_init_boot_footer_fingerprint=$STOCK_INIT_BOOT_FINGERPRINT"
    echo "stock_init_boot_partition_size=$STOCK_INIT_BOOT_PARTITION_SIZE"
    echo "stock_archive_zip=$STOCK_ARCHIVE_ZIP"
    echo "stock_archive_present=$STOCK_ARCHIVE_PRESENT"
    echo "service_archive=$SERVICE_ARCHIVE"
    echo "service_archive_present=$SERVICE_ARCHIVE_PRESENT"
    echo "avbtool_source=$AVBTOOL_SOURCE"
    echo "rescue_runbook=$RESCUE_RUNBOOK"
    echo "rescue_runbook_resolved=$RESCUE_RUNBOOK_RESOLVED"
    echo "rescue_validation_record=$RESCUE_VALIDATION_RECORD"
    echo "rescue_validation_record_resolved=$RESCUE_VALIDATION_RECORD_RESOLVED"
    echo "rescue_validation_status=$RESCUE_VALIDATION_STATUS"
    echo "rescue_restore_target_build=$RESCUE_RESTORE_TARGET_BUILD"
    echo "rescue_staged_stock_fingerprint=$RESCUE_STAGED_STOCK_FINGERPRINT"
    echo "rescue_staged_stock_footer_matches_staged_image=$RESCUE_STAGED_STOCK_MATCH"
    echo "operator_device_risk_tier=$DEVICE_RISK_TIER"
    echo "operator_rescue_path_exercised_on_other_hardware=$RESCUE_PATH_EXERCISED_ON_OTHER_HARDWARE"
    echo "operator_redundancy_ready=$REDUNDANCY_READY"
    echo "operator_stock_restore_set_reviewed=$STOCK_RESTORE_SET_REVIEWED"
    echo "operator_write_plan_reviewed=$WRITE_PLAN_REVIEWED"
    echo "operator_allow_adjacent_stock_set=$ALLOW_ADJACENT_STOCK_SET"
    echo "live_capture=$LIVE_CAPTURE"
    echo "live_capture_reason=$LIVE_CAPTURE_REASON"
    echo "live_serial=$LIVE_SERIAL"
    echo "live_product=$LIVE_PRODUCT"
    echo "live_build_fingerprint=$LIVE_BUILD_FINGERPRINT"
    echo "live_build_matches_expected=$LIVE_EXPECTED_BUILD_MATCH"
    echo "live_build_matches_rescue_target_build=$LIVE_RESCUE_TARGET_BUILD_MATCH"
    echo "live_bootimage_fingerprint=$LIVE_BOOTIMAGE_FINGERPRINT"
    echo "live_bootimage_device_state=$LIVE_BOOTIMAGE_DEVICE_STATE"
    echo "live_nothing_version_id=$LIVE_NOTHING_VERSION_ID"
    echo "live_matches_known_good_reserve_serial=$LIVE_RESERVE_SERIAL_MATCH"
    echo "live_staged_stock_footer_matches_bootimage=$LIVE_STAGED_STOCK_MATCH"
    echo "blockers_file=$BLOCKERS_FILE"
    echo "blocker_count=${#BLOCKERS[@]}"
    echo "blockers=$(join_lines "$BLOCKERS_FILE")"
} >"$SUMMARY_FILE"

cat "$SUMMARY_FILE"

if [ "$STATUS" = "blocked" ]; then
    echo
    echo "Preflight blockers:"
    sed -n '1,200p' "$BLOCKERS_FILE"
    exit 1
fi
