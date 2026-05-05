#!/bin/bash
# Expose OS - guarded P-MUSTANG module/bind audit 018 runner
# @ref LLP 0134#p-mustang - Porcelain may only run a new Pixel USB payload after a source-backed non-role-ladder variable is named.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-p-mustang-module-bind-audit-018.sh [--execute] [--attended-hub-ack]

Default behavior is a dry-run gate check. Execution flashes the prepared
mustang 018 init_boot, captures read-only USB/Type-C/module/bind/TCPM debugfs
state from Porcelain under the powered-hub topology, restores stock init_boot,
and pulls retained /metadata/aconfig evidence.

The payload does not write Type-C roles, USB roles, charger state, userdata, or
D6 rootfs state. It does temporarily flash init_boot and writes retained
metadata/aconfig evidence, so execution requires the Pixel write and physical
resource gates below.

Before execution, the board must claim:
  operator, powered-hub-keyboard, build-machine-adb-server,
  build-machine-fastboot, build-machine-usb-p-mustang, pixel-destructive-write.

Before execution, local filesystem locks must claim:
  build-machine-adb-server, build-machine-fastboot,
  build-machine-usb-p-mustang, pixel-destructive-write.

Environment:
  P_MUSTANG_STOCK_ORACLE_SUMMARY Defaults to latest P-MUSTANG stock oracle.
  PROBE_INIT_BOOT_IMAGE         Defaults to the P-MUSTANG 018 power-regulator,
                                google_cpm, role-switch supplier, and DP-altmode
                                t+28 refresh init_boot.
  EXPECTED_PROBE_INIT_BOOT_SHA256
                                SHA-256 guard for PROBE_INIT_BOOT_IMAGE.
  PROBE_BOOT_IMAGE              Defaults to the neutral common/GKI boot probe.
  EXPECTED_PROBE_BOOT_SHA256    SHA-256 guard for PROBE_BOOT_IMAGE.
  ANDROID_SERIAL                 Defaults to 58160DLCQ001ZL.
  FASTBOOT_SERIAL                Defaults to ANDROID_SERIAL.
  EXPOSE_BUILD_ROOT              Defaults to $HOME/expose-build.
  P_MUSTANG_MODULE_BIND_AUDIT_018_OUTPUT_ROOT
                                Optional output root override for isolated
                                dry-run gate tests.
  BOARD_FILE                     Defaults to docs/d6-fleet/board.md.
  LOCK_ROOT                      Defaults to $HOME/.expose/d6-fleet/locks.
  POST_FASTBOOT_BOOT_HOOK_COMMAND
                                Optional shell command run after fastboot boot
                                returns, useful for an attended hub-move alert.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
BOARD_FILE="${BOARD_FILE:-$REPO_ROOT/docs/d6-fleet/board.md}"
LOCK_ROOT="${LOCK_ROOT:-$HOME/.expose/d6-fleet/locks}"
SOURCE_REF="${P_MUSTANG_EXPECTED_SOURCE_REF:-$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null | tr -d '\r' || true)}"
SOURCE_REF_STATUS=local_git_head
if [ -n "${P_MUSTANG_EXPECTED_SOURCE_REF:-}" ]; then
    SOURCE_REF_STATUS=env_override
elif [ -z "$SOURCE_REF" ]; then
    SOURCE_REF=missing
    SOURCE_REF_STATUS=missing
fi
OUTPUT_ROOT="${P_MUSTANG_MODULE_BIND_AUDIT_018_OUTPUT_ROOT:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_ID="$STAMP"
OUTPUT_DIR="$OUTPUT_ROOT/$RUN_ID"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

P_MUSTANG_SERIAL="58160DLCQ001ZL"
ADB_SERIAL="${ANDROID_SERIAL:-$P_MUSTANG_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"
EXPECTED_BUILD_FINGERPRINT="${EXPECTED_BUILD_FINGERPRINT:-google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys}"
EXECUTE=no
ATTENDED_HUB_ACK=no

P_MUSTANG_STOCK_ORACLE_SUMMARY="${P_MUSTANG_STOCK_ORACLE_SUMMARY:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/stock-state/latest-p-mustang-stock-usb-oracle/summary.txt}"
PROBE_INIT_BOOT_IMAGE="${PROBE_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/images/p-mustang-module-bind-audit-018-dp-altmode-t28-refresh/init_boot.img}"
EXPECTED_PROBE_INIT_BOOT_SHA256="${EXPECTED_PROBE_INIT_BOOT_SHA256:-fe44a4200c7800d11670dfdbd9ed7b65ecdc6a21559362e701a9d4053e15482b}"
PROBE_BOOT_IMAGE="${PROBE_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/boot.img}"
EXPECTED_PROBE_BOOT_SHA256="${EXPECTED_PROBE_BOOT_SHA256:-38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
EXPECTED_STOCK_INIT_BOOT_SHA256="${EXPECTED_STOCK_INIT_BOOT_SHA256:-65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7}"
SHA256SUMS_FILE="${SHA256SUMS_FILE:-$EXPOSE_BUILD_ROOT/images/p-mustang-module-bind-audit-018-dp-altmode-t28-refresh/SHA256SUMS}"
EXPECTED_SHA256SUMS_SHA256="${EXPECTED_SHA256SUMS_SHA256:-c32e6bf6e0d0cd6440e1903e2d572c071b36642a77ec2c0764bd116e0ad4a71b}"
POST_FASTBOOT_BOOT_HOOK_COMMAND="${POST_FASTBOOT_BOOT_HOOK_COMMAND:-}"
RUN_PATH="$PATH"
FASTBOOT_HOOK_REAL=
FASTBOOT_HOOK_LOG=
PROBE_BOOT_RECORDED_FORCE_USB_COMM_CAPABLE=missing
PROBE_BOOT_RECORDED_POLICY=missing

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE=yes
            shift
            ;;
        --attended-hub-ack)
            ATTENDED_HUB_ACK=yes
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

publish_latest() {
    local reason="$1"

    if [ -d "$OUTPUT_ROOT/latest" ] && [ ! -L "$OUTPUT_ROOT/latest" ]; then
        summary_set latest_updated no
        summary_set latest_update_reason "latest_path_is_directory_$reason"
        echo "WARN: not updating latest because it is a real directory: $OUTPUT_ROOT/latest" >&2
        return
    fi

    ln -sfn "$RUN_ID" "$OUTPUT_ROOT/latest"
    summary_set latest_updated yes
    summary_set latest_update_reason "$reason"
}

trim() {
    awk '{$1=$1; print}'
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{ print $1 }'
    else
        echo "ERROR: Missing required command: sha256sum or shasum." >&2
        exit 1
    fi
}

parse_utc_epoch() {
    local timestamp="$1"

    date -u -d "$timestamp" +%s 2>/dev/null && return 0
    date -u -j -f "%Y-%m-%dT%H:%M:%SZ" "$timestamp" +%s 2>/dev/null && return 0
    return 1
}

board_claim_lane() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim_value(value) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            return value
        }
        trim_value($2) == resource {
            print trim_value($4)
            exit
        }
    ' "$BOARD_FILE"
}

board_claim_expires() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim_value(value) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            return value
        }
        trim_value($2) == resource {
            print trim_value($6)
            exit
        }
    ' "$BOARD_FILE"
}

board_operator_status() {
    awk -F: '
        $1 == "Operator status" {
            value = substr($0, index($0, ":") + 1)
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            print value
            exit
        }
    ' "$BOARD_FILE" 2>/dev/null
}

lock_claim_lane() {
    local resource="$1"
    local owner_file
    local lane

    owner_file="$(lock_owner_file "$resource")"
    lane="$(awk -F= '$1 == "lane" { print $2; exit }' "$owner_file" 2>/dev/null | trim)"
    if [ -n "$lane" ]; then
        printf '%s\n' "$lane"
        return
    fi

    lane="$(awk -F: 'tolower($1) == "lane" { print $2; exit }' "$owner_file" 2>/dev/null | trim)"
    if [ -n "$lane" ]; then
        printf '%s\n' "$lane"
        return
    fi

    awk -F'|' 'NF >= 2 { print $2; exit }' "$owner_file" 2>/dev/null | trim
}

lock_claim_source_ref() {
    local resource="$1"
    local owner_file

    owner_file="$(lock_owner_file "$resource")"
    awk -F= '$1 == "source_ref" { print substr($0, length($1) + 2); exit }' "$owner_file" 2>/dev/null | trim
}

lock_claim_expires() {
    local resource="$1"
    local owner_file
    local expires

    owner_file="$(lock_owner_file "$resource")"
    expires="$(awk -F= '$1 == "expires" || $1 == "expires_utc" { print substr($0, length($1) + 2); exit }' "$owner_file" 2>/dev/null | trim)"
    if [ -n "$expires" ]; then
        printf '%s\n' "$expires"
        return
    fi

    expires="$(awk -F: 'tolower($1) == "expires" || tolower($1) == "expires_utc" { print $2; exit }' "$owner_file" 2>/dev/null | trim)"
    if [ -n "$expires" ]; then
        printf '%s\n' "$expires"
        return
    fi

    awk -F'|' 'NF >= 5 { print $5; exit }' "$owner_file" 2>/dev/null | trim
}

lock_owner_file() {
    local resource="$1"
    local owner_file

    for owner_file in \
        "$LOCK_ROOT/$resource.lock/owner" \
        "$LOCK_ROOT/$resource.lock/claim.txt" \
        "$LOCK_ROOT/$resource/owner" \
        "$LOCK_ROOT/$resource/claim.txt" \
        "$LOCK_ROOT/$resource.lock" \
        "$LOCK_ROOT/$resource"
    do
        if [ -f "$owner_file" ]; then
            printf '%s\n' "$owner_file"
            return
        fi
    done

    printf '%s\n' "$LOCK_ROOT/$resource.lock/owner"
}

record_board_claim() {
    local resource="$1"
    local lane=missing
    local expires=missing

    if [ -f "$BOARD_FILE" ]; then
        lane="$(board_claim_lane "$resource")"
        expires="$(board_claim_expires "$resource")"
    fi
    summary_set "board_${resource}_lane" "${lane:-missing}"
    summary_set "board_${resource}_expires" "${expires:-missing}"
}

record_lock_claim() {
    local resource="$1"
    local owner_file
    local lane=missing
    local source_ref=missing
    local expires=missing

    owner_file="$(lock_owner_file "$resource")"
    if [ -f "$owner_file" ]; then
        lane="$(lock_claim_lane "$resource")"
        source_ref="$(lock_claim_source_ref "$resource")"
        expires="$(lock_claim_expires "$resource")"
    fi
    summary_set "lock_${resource}_lane" "${lane:-missing}"
    summary_set "lock_${resource}_source_ref" "${source_ref:-missing}"
    summary_set "lock_${resource}_expires" "${expires:-missing}"
    summary_set "lock_${resource}_owner_file" "$owner_file"
}

require_operator_available() {
    local status

    if [ ! -f "$BOARD_FILE" ]; then
        summary_set result BLOCKED_BOARD_FILE_MISSING
        summary_set blocked_board_file "$BOARD_FILE"
        echo "ERROR: Board file not found: $BOARD_FILE" >&2
        exit 2
    fi

    status="$(board_operator_status)"
    summary_set board_operator_status "${status:-missing}"
    if [ -z "$status" ] || [ "$status" = "-" ]; then
        summary_set result BLOCKED_OPERATOR_STATUS_MISSING
        echo "ERROR: --execute requires an explicit available operator status in $BOARD_FILE." >&2
        exit 2
    fi

    case "$status" in
        *unavailable*|*asleep*|*no-attended-runs*)
            summary_set result BLOCKED_OPERATOR_UNAVAILABLE
            summary_set blocked_operator_status "$status"
            echo "ERROR: --execute is blocked because board Operator status is '$status'." >&2
            exit 2
            ;;
    esac
}

require_board_claim() {
    local resource="$1"
    local lane
    local expires
    local now_epoch
    local expires_epoch

    if [ ! -f "$BOARD_FILE" ]; then
        summary_set result BLOCKED_BOARD_FILE_MISSING
        summary_set blocked_board_file "$BOARD_FILE"
        echo "ERROR: Board file not found: $BOARD_FILE" >&2
        exit 2
    fi

    lane="$(board_claim_lane "$resource")"
    if [ "$lane" != P-MUSTANG ]; then
        summary_set result BLOCKED_BOARD_CLAIM_NOT_P_MUSTANG
        summary_set blocked_resource "$resource"
        summary_set blocked_expected_lane P-MUSTANG
        summary_set blocked_actual_lane "${lane:-missing}"
        echo "ERROR: --execute requires board claim $resource -> P-MUSTANG; got '${lane:-missing}'." >&2
        exit 2
    fi

    expires="$(board_claim_expires "$resource")"
    if [ -z "$expires" ] || [ "$expires" = "-" ]; then
        summary_set result BLOCKED_BOARD_CLAIM_EXPIRY_MISSING
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "${expires:-missing}"
        echo "ERROR: --execute requires non-expired board claim $resource; expires is '${expires:-missing}'." >&2
        exit 2
    fi

    now_epoch="$(date -u +%s)"
    if ! expires_epoch="$(parse_utc_epoch "$expires")"; then
        summary_set result BLOCKED_BOARD_CLAIM_EXPIRY_UNPARSEABLE
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "$expires"
        echo "ERROR: Could not parse board expiry for $resource: $expires" >&2
        exit 2
    fi
    if [ "$expires_epoch" -le "$now_epoch" ]; then
        summary_set result BLOCKED_BOARD_CLAIM_EXPIRED
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "$expires"
        echo "ERROR: --execute requires current board claim $resource; expired at $expires." >&2
        exit 2
    fi
}

require_lock_claim() {
    local resource="$1"
    local owner_file
    local lane
    local source_ref
    local expires
    local now_epoch
    local expires_epoch

    owner_file="$(lock_owner_file "$resource")"
    if [ ! -f "$owner_file" ]; then
        summary_set result BLOCKED_LOCK_OWNER_MISSING
        summary_set blocked_resource "$resource"
        summary_set blocked_owner_file "$owner_file"
        echo "ERROR: --execute requires lock owner file: $owner_file" >&2
        exit 2
    fi

    lane="$(lock_claim_lane "$resource")"
    if [ "$lane" != P-MUSTANG ]; then
        summary_set result BLOCKED_LOCK_NOT_P_MUSTANG
        summary_set blocked_resource "$resource"
        summary_set blocked_expected_lane P-MUSTANG
        summary_set blocked_actual_lane "${lane:-missing}"
        echo "ERROR: --execute requires lock $resource -> P-MUSTANG; got '${lane:-missing}'." >&2
        exit 2
    fi

    expires="$(lock_claim_expires "$resource")"
    if [ -z "$expires" ] || [ "$expires" = "-" ]; then
        summary_set result BLOCKED_LOCK_EXPIRY_MISSING
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "${expires:-missing}"
        echo "ERROR: --execute requires non-expired lock $resource; expires is '${expires:-missing}'." >&2
        exit 2
    fi

    now_epoch="$(date -u +%s)"
    if ! expires_epoch="$(parse_utc_epoch "$expires")"; then
        summary_set result BLOCKED_LOCK_EXPIRY_UNPARSEABLE
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "$expires"
        echo "ERROR: Could not parse lock expiry for $resource: $expires" >&2
        exit 2
    fi
    if [ "$expires_epoch" -le "$now_epoch" ]; then
        summary_set result BLOCKED_LOCK_EXPIRED
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "$expires"
        echo "ERROR: --execute requires current lock $resource; expired at $expires." >&2
        exit 2
    fi

    source_ref="$(lock_claim_source_ref "$resource")"
    if [ -z "$source_ref" ]; then
        summary_set result BLOCKED_LOCK_SOURCE_REF_MISSING
        summary_set blocked_resource "$resource"
        summary_set blocked_expected_source_ref "$SOURCE_REF"
        echo "ERROR: --execute requires lock $resource to include source_ref=$SOURCE_REF." >&2
        exit 2
    fi

    if [ "$source_ref" != "$SOURCE_REF" ]; then
        summary_set result BLOCKED_LOCK_SOURCE_REF_MISMATCH
        summary_set blocked_resource "$resource"
        summary_set blocked_expected_source_ref "$SOURCE_REF"
        summary_set blocked_actual_source_ref "$source_ref"
        echo "ERROR: --execute requires lock $resource source_ref=$SOURCE_REF; got '$source_ref'." >&2
        exit 2
    fi
}

require_execute_claims_and_locks() {
    local resource

    require_operator_available

    for resource in operator powered-hub-keyboard build-machine-adb-server build-machine-fastboot build-machine-usb-p-mustang pixel-destructive-write; do
        require_board_claim "$resource"
    done

    for resource in build-machine-adb-server build-machine-fastboot build-machine-usb-p-mustang pixel-destructive-write; do
        require_lock_claim "$resource"
    done
}

check_file_hash() {
    local label="$1"
    local path="$2"
    local expected="$3"
    local actual

    summary_set "${label}_path" "$path"
    summary_set "${label}_expected_sha256" "$expected"
    if [ ! -f "$path" ]; then
        summary_set "${label}_status" missing
        return 1
    fi
    actual="$(sha256_file "$path")"
    summary_set "${label}_actual_sha256" "$actual"
    if [ "$actual" != "$expected" ]; then
        summary_set "${label}_status" mismatch
        return 1
    fi
    summary_set "${label}_status" pass
    return 0
}

metadata_value_from_file() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

probe_boot_metadata_value() {
    local key="$1"
    local probe_boot_dir="${PROBE_BOOT_IMAGE%/*}"
    local candidate
    local value

    for candidate in "$probe_boot_dir/manifest.txt" "$probe_boot_dir/inputs.txt"; do
        [ -f "$candidate" ] || continue
        value="$(metadata_value_from_file "$key" "$candidate")"
        if [ -n "$value" ]; then
            printf '%s\n' "$value"
            return
        fi
    done
}

probe_boot_metadata_file() {
    local probe_boot_dir="${PROBE_BOOT_IMAGE%/*}"
    local candidate

    for candidate in "$probe_boot_dir/manifest.txt" "$probe_boot_dir/inputs.txt"; do
        if [ -f "$candidate" ]; then
            printf '%s\n' "$candidate"
            return
        fi
    done

    printf 'missing\n'
}

record_probe_boot_metadata() {
    local cmdline
    local force_usb_comm_capable
    local label
    local policy

    cmdline="$(probe_boot_metadata_value boot_cmdline_append)"
    if [ -z "$cmdline" ]; then
        cmdline="$(probe_boot_metadata_value output_cmdline)"
    fi
    label="$(probe_boot_metadata_value probe_label)"
    if [ -z "$label" ]; then
        label="$(probe_boot_metadata_value probe_tag)"
    fi

    if [ -z "$cmdline" ]; then
        force_usb_comm_capable=unknown
    else
        case " $cmdline " in
            *" tcpci_maxim.force_usb_comm_capable=1 "*)
                force_usb_comm_capable=yes
                ;;
            *)
                force_usb_comm_capable=no
                ;;
        esac
    fi

    case "$label:$force_usb_comm_capable" in
        pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002:no)
            policy=neutral_common_gki_no_force_usb_comm
            ;;
        p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001:yes)
            policy=max77759_force_usb_comm_capable
            ;;
        *:yes)
            policy=force_usb_comm_capable
            ;;
        *:no)
            policy=no_force_usb_comm_capable
            ;;
        *)
            policy=unknown_missing_probe_boot_cmdline
            ;;
    esac

    summary_set probe_boot_metadata_file "$(probe_boot_metadata_file)"
    summary_set probe_boot_label "${label:-missing}"
    summary_set probe_boot_cmdline_append "${cmdline:-missing}"
    summary_set probe_boot_force_usb_comm_capable "$force_usb_comm_capable"
    summary_set probe_boot_policy "$policy"
    PROBE_BOOT_RECORDED_FORCE_USB_COMM_CAPABLE="$force_usb_comm_capable"
    PROBE_BOOT_RECORDED_POLICY="$policy"
}

check_probe_boot_policy() {
    case "$PROBE_BOOT_RECORDED_FORCE_USB_COMM_CAPABLE:$PROBE_BOOT_RECORDED_POLICY" in
        no:neutral_common_gki_no_force_usb_comm)
            summary_set probe_boot_policy_status pass
            return 0
            ;;
        yes:*)
            summary_set probe_boot_policy_status force_usb_comm_capable_blocked
            return 1
            ;;
        *)
            summary_set probe_boot_policy_status not_neutral
            return 1
            ;;
    esac
}

check_stock_oracle() {
    local status=pass
    local value

    summary_set p_mustang_stock_oracle_summary "$P_MUSTANG_STOCK_ORACLE_SUMMARY"
    if [ ! -f "$P_MUSTANG_STOCK_ORACLE_SUMMARY" ]; then
        summary_set p_mustang_stock_oracle_status missing
        return 1
    fi

    value="$(summary_value result "$P_MUSTANG_STOCK_ORACLE_SUMMARY")"
    summary_set p_mustang_stock_oracle_result "${value:-missing}"
    if [ "$value" != STOCK_USB_ORACLE_CAPTURE_COMPLETE ]; then
        status=fail
    fi

    value="$(summary_value ro_product_device "$P_MUSTANG_STOCK_ORACLE_SUMMARY")"
    summary_set p_mustang_stock_oracle_product "${value:-missing}"
    if [ "$value" != "$EXPECTED_ADB_PRODUCT" ]; then
        status=fail
    fi

    value="$(summary_value ro_build_fingerprint "$P_MUSTANG_STOCK_ORACLE_SUMMARY")"
    summary_set p_mustang_stock_oracle_fingerprint "${value:-missing}"
    if [ "$value" != "$EXPECTED_BUILD_FINGERPRINT" ]; then
        status=fail
    fi

    value="$(summary_value sys_boot_completed "$P_MUSTANG_STOCK_ORACLE_SUMMARY")"
    summary_set p_mustang_stock_oracle_boot_completed "${value:-missing}"
    if [ "$value" != 1 ]; then
        status=fail
    fi

    summary_set p_mustang_stock_oracle_status "$status"
    [ "$status" = pass ]
}

setup_fastboot_boot_hook() {
    local hook_dir

    if [ -z "$POST_FASTBOOT_BOOT_HOOK_COMMAND" ]; then
        return
    fi

    FASTBOOT_HOOK_REAL="$(command -v fastboot)"
    FASTBOOT_HOOK_LOG="$OUTPUT_DIR/post-fastboot-boot-hook.log"
    hook_dir="$OUTPUT_DIR/fastboot-hook-bin"
    mkdir -p "$hook_dir"
    cat >"$hook_dir/fastboot" <<'EOF_FASTBOOT_HOOK'
#!/bin/bash

"$P_MUSTANG_REAL_FASTBOOT" "$@"
rc=$?

if [ "$rc" -eq 0 ]; then
    for arg in "$@"; do
        if [ "$arg" = boot ]; then
            {
                echo "hook_utc=$(date -u +%Y%m%dT%H%M%SZ)"
                echo "args=$*"
                /bin/sh -c "$P_MUSTANG_POST_FASTBOOT_BOOT_HOOK_COMMAND"
                echo "hook_rc=$?"
            } >>"$P_MUSTANG_POST_FASTBOOT_BOOT_HOOK_LOG" 2>&1
            break
        fi
    done
fi

exit "$rc"
EOF_FASTBOOT_HOOK
    chmod +x "$hook_dir/fastboot"
    RUN_PATH="$hook_dir:$PATH"
    summary_set post_fastboot_boot_hook_command "$POST_FASTBOOT_BOOT_HOOK_COMMAND"
    summary_set post_fastboot_boot_hook_log "$FASTBOOT_HOOK_LOG"
    summary_set post_fastboot_boot_hook_real_fastboot "$FASTBOOT_HOOK_REAL"
}

require_command awk
require_command date
require_command mkdir

mkdir -p "$OUTPUT_ROOT"
collision=1
while [ -e "$OUTPUT_DIR" ]; do
    RUN_ID="$STAMP-$collision"
    OUTPUT_DIR="$OUTPUT_ROOT/$RUN_ID"
    SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
    collision=$((collision + 1))
done
mkdir -p "$OUTPUT_DIR"

{
    echo "timestamp_utc=$STAMP"
    echo "run_id=$RUN_ID"
    echo "execute=$EXECUTE"
    echo "attended_hub_ack=$ATTENDED_HUB_ACK"
    echo "android_serial=$ADB_SERIAL"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "expected_adb_product=$EXPECTED_ADB_PRODUCT"
    echo "expected_fastboot_product=$EXPECTED_FASTBOOT_PRODUCT"
    echo "expected_build_fingerprint=$EXPECTED_BUILD_FINGERPRINT"
    echo "output_dir=$OUTPUT_DIR"
    echo "source_ref=$SOURCE_REF"
    echo "source_ref_status=$SOURCE_REF_STATUS"
    echo "board_file=$BOARD_FILE"
    echo "lock_root=$LOCK_ROOT"
    echo "payload_policy=no_typec_role_usb_role_charger_userdata_or_d6_rootfs_writes"
    echo "phone_write_policy=temporary_init_boot_flash_and_retained_metadata_aconfig_evidence"
} >"$SUMMARY_FILE"

summary_set board_operator_status "$(board_operator_status || true)"

for resource in operator powered-hub-keyboard build-machine-adb-server build-machine-fastboot build-machine-usb-p-mustang pixel-destructive-write; do
    record_board_claim "$resource"
done
for resource in build-machine-adb-server build-machine-fastboot build-machine-usb-p-mustang pixel-destructive-write; do
    record_lock_claim "$resource"
done

GAP_COUNT=0
if ! check_stock_oracle; then
    GAP_COUNT=$((GAP_COUNT + 1))
fi

record_probe_boot_metadata
if ! check_probe_boot_policy; then
    GAP_COUNT=$((GAP_COUNT + 1))
fi

for spec in \
    "probe_init_boot:$PROBE_INIT_BOOT_IMAGE:$EXPECTED_PROBE_INIT_BOOT_SHA256" \
    "probe_boot:$PROBE_BOOT_IMAGE:$EXPECTED_PROBE_BOOT_SHA256" \
    "stock_init_boot:$STOCK_INIT_BOOT_IMAGE:$EXPECTED_STOCK_INIT_BOOT_SHA256" \
    "artifact_sha256s:$SHA256SUMS_FILE:$EXPECTED_SHA256SUMS_SHA256"
do
    IFS=: read -r label path expected <<EOF_SPEC
$spec
EOF_SPEC
    if ! check_file_hash "$label" "$path" "$expected"; then
        GAP_COUNT=$((GAP_COUNT + 1))
    fi
done

summary_set gate_gap_count "$GAP_COUNT"

if [ "$GAP_COUNT" -ne 0 ]; then
    summary_set result BLOCKED_GATES_INCOMPLETE
    summary_set latest_updated no
    summary_set latest_update_reason blocked_gates_incomplete
    echo "P-MUSTANG module/bind audit 018 is blocked; see $SUMMARY_FILE"
    if [ "$EXECUTE" = yes ]; then
        exit 2
    fi
    exit 0
fi

if [ "$EXECUTE" != yes ]; then
    summary_set result DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
    publish_latest dry_run_ready
    echo "P-MUSTANG module/bind audit 018 artifact gates pass; execution still requires P-MUSTANG board claims, locks, and --attended-hub-ack."
    echo "Saved dry run to: $OUTPUT_DIR"
    exit 0
fi

if [ "$ATTENDED_HUB_ACK" != yes ]; then
    summary_set result BLOCKED_ATTENDED_HUB_ACK_MISSING
    echo "ERROR: --execute requires --attended-hub-ack for physical hub/keyboard observation and recovery." >&2
    exit 2
fi

require_execute_claims_and_locks
require_command adb
require_command fastboot
require_command tee
setup_fastboot_boot_hook
publish_latest execute_started

LABEL="p-mustang-module-bind-audit-018-readonly-run-$RUN_ID"
RUN_SUMMARY="$EXPOSE_BUILD_ROOT/images/$LABEL.summary.txt"
RUN_LOG="$OUTPUT_DIR/module-bind-audit-018.log"

summary_set run_label "$LABEL"
summary_set run_summary "$RUN_SUMMARY"
summary_set run_log "$RUN_LOG"

PATH="$RUN_PATH" \
P_MUSTANG_REAL_FASTBOOT="$FASTBOOT_HOOK_REAL" \
P_MUSTANG_POST_FASTBOOT_BOOT_HOOK_COMMAND="$POST_FASTBOOT_BOOT_HOOK_COMMAND" \
P_MUSTANG_POST_FASTBOOT_BOOT_HOOK_LOG="$FASTBOOT_HOOK_LOG" \
ANDROID_SERIAL="$ADB_SERIAL" \
FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
PIXEL_SERIAL="$ADB_SERIAL" \
EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
PROBE_LABEL="$LABEL" \
PROBE_INIT_BOOT_IMAGE="$PROBE_INIT_BOOT_IMAGE" \
EXPECTED_PROBE_INIT_BOOT_SHA256="$EXPECTED_PROBE_INIT_BOOT_SHA256" \
PROBE_BOOT_IMAGE="$PROBE_BOOT_IMAGE" \
STOCK_INIT_BOOT_IMAGE="$STOCK_INIT_BOOT_IMAGE" \
SUMMARY_PATH="$RUN_SUMMARY" \
POLL_LOG_PATH="${RUN_SUMMARY%.summary.txt}.poll.txt" \
WAIT_FOR_FASTBOOT_RETURN_SECONDS=1200 \
RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS=600 \
USB_POLL_INTERVAL_SECONDS=5 \
METADATA_ACONFIG_PATTERNS='expose-pixel-d4-018-*.txt' \
DURABLE_STAGE0_MARKER_PATH=/metadata/aconfig/expose-pixel-d4-018-module-bind-audit-phase.txt \
"$SCRIPT_DIR/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh" | tee "$RUN_LOG"

summary_set result MODULE_BIND_AUDIT_018_RUN_COMPLETE_REVIEW_REQUIRED
