#!/bin/bash
# Expose OS - review a P-GREEN MAX77759 USB data-switch handoff run
# @ref LLP 0134#p-green - Green's risky MAX77759 result must be reviewed as Green evidence before it can influence D6 routing or P-MUSTANG replication.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/review-p-green-max77759-handoff.sh [--wrapper-summary FILE | --run-summary FILE]

Reviews the output of scripts/run-p-green-max77759-handoff.sh after a real
attended run. The review checks:
  - the wrapper gate summary, when supplied;
  - the inner Pixel no-handoff run summary and stock restore;
  - the post-restore evidence bundle; and
  - the USB signal delta against the retained P-MUSTANG 017 baseline.

This script is read-only. A positive USB delta is not a D6 claim; display,
keyboard shell, persistence, recovery, and reproduction gates still need their
own evidence.

Options:
  --wrapper-summary FILE       P-GREEN handoff wrapper summary.
  --run-summary FILE           Inner run-pixel-10-pro-xl-d1b-prekeyboard summary.
  --baseline-dir DIR           Baseline Pixel USB evidence bundle.
  --baseline-prefix PREFIX     Baseline filename stem. Default: expose-pixel-d4-017.
  --candidate-prefix PREFIX    Candidate filename stem. Default: expose-pixel-d4-017.
  --comparison-log FILE        Where to save compare-pixel-usb-evidence output.
  -h, --help                   Show this help.

Environment:
  EXPOSE_BUILD_ROOT            Defaults to $HOME/expose-build.
  EXPECTED_SERIAL              Defaults to 63180DLCQ000AN.
  EXPECTED_PRODUCT             Defaults to mustang.
  EXPECTED_BUILD_FINGERPRINT   Defaults to CP1A.260405.005 mustang stock.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
EXPECTED_SERIAL="${EXPECTED_SERIAL:-63180DLCQ000AN}"
EXPECTED_PRODUCT="${EXPECTED_PRODUCT:-mustang}"
EXPECTED_BUILD_FINGERPRINT="${EXPECTED_BUILD_FINGERPRINT:-google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys}"
EXPECTED_PROBE_INIT_BOOT_SHA256="${EXPECTED_PROBE_INIT_BOOT_SHA256:-e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0}"
EXPECTED_PROBE_BOOT_SHA256="${EXPECTED_PROBE_BOOT_SHA256:-2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749}"
EXPECTED_STOCK_INIT_BOOT_SHA256="${EXPECTED_STOCK_INIT_BOOT_SHA256:-65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7}"
BASELINE_DIR="${BASELINE_DIR:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z}"
BASELINE_PREFIX="${BASELINE_PREFIX:-expose-pixel-d4-017}"
CANDIDATE_PREFIX="${CANDIDATE_PREFIX:-expose-pixel-d4-017}"
WRAPPER_SUMMARY=""
RUN_SUMMARY=""
COMPARISON_LOG=""
POSITIONAL=()

while [ "$#" -gt 0 ]; do
    case "$1" in
        --wrapper-summary)
            [ "$#" -ge 2 ] || { echo "ERROR: --wrapper-summary requires a value." >&2; exit 2; }
            WRAPPER_SUMMARY="$2"
            shift 2
            ;;
        --run-summary)
            [ "$#" -ge 2 ] || { echo "ERROR: --run-summary requires a value." >&2; exit 2; }
            RUN_SUMMARY="$2"
            shift 2
            ;;
        --baseline-dir)
            [ "$#" -ge 2 ] || { echo "ERROR: --baseline-dir requires a value." >&2; exit 2; }
            BASELINE_DIR="$2"
            shift 2
            ;;
        --baseline-prefix)
            [ "$#" -ge 2 ] || { echo "ERROR: --baseline-prefix requires a value." >&2; exit 2; }
            BASELINE_PREFIX="$2"
            shift 2
            ;;
        --candidate-prefix)
            [ "$#" -ge 2 ] || { echo "ERROR: --candidate-prefix requires a value." >&2; exit 2; }
            CANDIDATE_PREFIX="$2"
            shift 2
            ;;
        --comparison-log)
            [ "$#" -ge 2 ] || { echo "ERROR: --comparison-log requires a value." >&2; exit 2; }
            COMPARISON_LOG="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            POSITIONAL+=("$1")
            shift
            ;;
    esac
done

if [ "${#POSITIONAL[@]}" -gt 1 ]; then
    usage
    exit 2
fi

summary_value_from() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

if [ "${#POSITIONAL[@]}" -eq 1 ]; then
    if [ -n "$(summary_value_from run_summary "${POSITIONAL[0]}")" ]; then
        WRAPPER_SUMMARY="${POSITIONAL[0]}"
    else
        RUN_SUMMARY="${POSITIONAL[0]}"
    fi
fi

if [ -z "$WRAPPER_SUMMARY" ] && [ -z "$RUN_SUMMARY" ]; then
    WRAPPER_SUMMARY="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs/latest/summary.txt" 2>/dev/null || true)"
fi

PASS_COUNT=0
GAP_COUNT=0

status_line() {
    local status="$1"
    local gate="$2"
    local detail="$3"

    printf '%-5s %s - %s\n' "$status" "$gate" "$detail"
    case "$status" in
        PASS) PASS_COUNT=$((PASS_COUNT + 1)) ;;
        GAP) GAP_COUNT=$((GAP_COUNT + 1)) ;;
    esac
}

summary_value() {
    summary_value_from "$1" "$RUN_SUMMARY"
}

wrapper_value() {
    summary_value_from "$1" "$WRAPPER_SUMMARY"
}

require_file() {
    local path="$1"
    local gate="$2"

    if [ -f "$path" ]; then
        status_line PASS "$gate" "$path"
    else
        status_line GAP "$gate" "missing $path"
    fi
}

require_dir() {
    local path="$1"
    local gate="$2"

    if [ -d "$path" ]; then
        status_line PASS "$gate" "$path"
    else
        status_line GAP "$gate" "missing $path"
    fi
}

value_equals() {
    local gate="$1"
    local actual="$2"
    local expected="$3"

    if [ "$actual" = "$expected" ]; then
        status_line PASS "$gate" "$actual"
    else
        status_line GAP "$gate" "expected '$expected', got '${actual:-missing}'"
    fi
}

value_nonempty() {
    local gate="$1"
    local actual="$2"

    if [ -n "$actual" ]; then
        status_line PASS "$gate" "$actual"
    else
        status_line GAP "$gate" "missing"
    fi
}

trim_field() {
    sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
}

comparison_value() {
    local key="$1"
    local column="$2"

    awk -F'|' -v key="$key" -v column="$column" '
        {
            left = $1
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", left)
            if (left == key) {
                value = $(column)
                gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
                print value
                found=1
                exit
            }
        }
        END {
            if (!found) {
                print "missing"
            }
        }
    ' "$COMPARISON_LOG"
}

echo "P-GREEN MAX77759 Handoff Review"
echo "expected_serial=$EXPECTED_SERIAL"
echo "expected_product=$EXPECTED_PRODUCT"
echo "baseline_dir=$BASELINE_DIR"
echo "baseline_prefix=$BASELINE_PREFIX"
echo "candidate_prefix=$CANDIDATE_PREFIX"
echo

if [ -n "$WRAPPER_SUMMARY" ]; then
    echo "wrapper_summary=$WRAPPER_SUMMARY"
    require_file "$WRAPPER_SUMMARY" wrapper_summary
    if [ -f "$WRAPPER_SUMMARY" ]; then
        value_equals wrapper_result "$(wrapper_value result)" MAX77759_HANDOFF_RUN_COMPLETE_REVIEW_REQUIRED
        value_equals wrapper_qualification_result "$(wrapper_value qualification_result)" PASS_QUALIFICATION_SMOKE
        value_equals wrapper_probe_init_boot_status "$(wrapper_value probe_init_boot_status)" pass
        value_equals wrapper_probe_boot_status "$(wrapper_value probe_boot_status)" pass
        value_equals wrapper_stock_init_boot_status "$(wrapper_value stock_init_boot_status)" pass
        RUN_SUMMARY="${RUN_SUMMARY:-$(wrapper_value run_summary)}"
    fi
fi

echo "run_summary=${RUN_SUMMARY:-missing}"
require_file "${RUN_SUMMARY:-missing}" run_summary
if [ ! -f "${RUN_SUMMARY:-}" ]; then
    echo
    echo "pass_count=$PASS_COUNT"
    echo "gap_count=$GAP_COUNT"
    echo "result=FAIL_REVIEW_GAPS"
    exit 3
fi

value_equals run_result "$(summary_value result)" done
value_equals android_serial "$(summary_value android_serial)" "$EXPECTED_SERIAL"
value_equals fastboot_serial "$(summary_value fastboot_serial)" "$EXPECTED_SERIAL"
value_equals probe_init_boot_image_sha256 "$(summary_value probe_init_boot_image_sha256)" "$EXPECTED_PROBE_INIT_BOOT_SHA256"
value_equals probe_boot_image_sha256 "$(summary_value probe_boot_image_sha256)" "$EXPECTED_PROBE_BOOT_SHA256"
value_equals stock_init_boot_image_sha256 "$(summary_value stock_init_boot_image_sha256)" "$EXPECTED_STOCK_INIT_BOOT_SHA256"
value_equals preflight_adb_state "$(summary_value preflight_adb_state)" device
value_equals preflight_product "$(summary_value preflight_product)" "$EXPECTED_PRODUCT"
value_equals preflight_build_fingerprint "$(summary_value preflight_build_fingerprint)" "$EXPECTED_BUILD_FINGERPRINT"

ACTIVE_SLOT="$(summary_value active_slot)"
case "$ACTIVE_SLOT" in
    a|b) status_line PASS active_slot "$ACTIVE_SLOT" ;;
    *) status_line GAP active_slot "expected a or b, got '${ACTIVE_SLOT:-missing}'" ;;
esac
value_equals init_boot_partition "$(summary_value init_boot_partition)" "init_boot_${ACTIVE_SLOT}"
value_equals no_handoff_fastboot_return "$(summary_value no_handoff_fastboot_return)" 1
value_equals restore_stock_init_boot_begin "$(summary_value restore_stock_init_boot_begin)" 1
value_equals fastboot_return_product "$(summary_value fastboot_return_product)" "$EXPECTED_PRODUCT"

EVIDENCE_DIR="$(summary_value postrestore_evidence_dir)"
EVIDENCE_SUMMARY="$EVIDENCE_DIR/summary.txt"
require_dir "$EVIDENCE_DIR" postrestore_evidence_dir
require_file "$EVIDENCE_SUMMARY" postrestore_evidence_summary

postrestore_value() {
    local run_key="$1"
    local evidence_key="$2"
    local value

    value="$(summary_value "$run_key")"
    if [ -z "$value" ] && [ -f "$EVIDENCE_SUMMARY" ]; then
        value="$(summary_value_from "$evidence_key" "$EVIDENCE_SUMMARY")"
    fi
    printf '%s\n' "$value"
}

value_equals postrestore_adb_state "$(postrestore_value postrestore_adb_state adb_state)" device
value_equals postrestore_boot_completed "$(postrestore_value postrestore_boot_completed boot_completed)" 1
value_equals postrestore_build_fingerprint "$(postrestore_value postrestore_build_fingerprint build_fingerprint)" "$EXPECTED_BUILD_FINGERPRINT"
value_nonempty postrestore_proc_version "$(postrestore_value postrestore_proc_version proc_version)"
if [ -f "$EVIDENCE_SUMMARY" ]; then
    value_equals evidence_serial "$(summary_value_from serial "$EVIDENCE_SUMMARY")" "$EXPECTED_SERIAL"
    value_equals evidence_adb_state "$(summary_value_from adb_state "$EVIDENCE_SUMMARY")" device
    value_equals evidence_boot_completed "$(summary_value_from boot_completed "$EVIDENCE_SUMMARY")" 1
    value_equals evidence_build_fingerprint "$(summary_value_from build_fingerprint "$EVIDENCE_SUMMARY")" "$EXPECTED_BUILD_FINGERPRINT"
    value_equals evidence_verifiedbootstate "$(summary_value_from verifiedbootstate "$EVIDENCE_SUMMARY")" orange
    value_equals evidence_flash_locked "$(summary_value_from flash_locked "$EVIDENCE_SUMMARY")" 0
fi

if [ -z "$COMPARISON_LOG" ]; then
    COMPARISON_LOG="${RUN_SUMMARY%.summary.txt}.max77759-usb-comparison.txt"
fi
mkdir -p "$(dirname "$COMPARISON_LOG")"

set +e
"$SCRIPT_DIR/compare-pixel-usb-evidence-signals.sh" \
    --baseline-prefix "$BASELINE_PREFIX" \
    --candidate-prefix "$CANDIDATE_PREFIX" \
    "$BASELINE_DIR" "$EVIDENCE_DIR" >"$COMPARISON_LOG" 2>&1
COMPARE_RC=$?
set -e

if [ "$COMPARE_RC" -eq 0 ]; then
    status_line PASS usb_comparison "exit=0 log=$COMPARISON_LOG"
else
    status_line GAP usb_comparison "exit=$COMPARE_RC log=$COMPARISON_LOG"
fi

BASELINE_VERDICT="$(comparison_value verdict 2)"
CANDIDATE_VERDICT="$(comparison_value verdict 3)"
CANDIDATE_DOWNSTREAM="$(comparison_value downstream 3)"
CANDIDATE_HID="$(comparison_value hid 3)"
CANDIDATE_INPUT="$(comparison_value input 3)"
CANDIDATE_USB_COMM_TRUE="$(comparison_value usb_comm_true 3)"

echo
echo "baseline_verdict=$BASELINE_VERDICT"
echo "candidate_verdict=$CANDIDATE_VERDICT"
echo "candidate_downstream=$CANDIDATE_DOWNSTREAM"
echo "candidate_hid=$CANDIDATE_HID"
echo "candidate_input=$CANDIDATE_INPUT"
echo "candidate_usb_comm_true=$CANDIDATE_USB_COMM_TRUE"
echo "comparison_log=$COMPARISON_LOG"
echo "pass_count=$PASS_COUNT"
echo "gap_count=$GAP_COUNT"

if [ "$GAP_COUNT" -ne 0 ]; then
    echo "result=FAIL_REVIEW_GAPS"
    exit 3
fi

if [ "$CANDIDATE_VERDICT" = "PROOF_D4_KEYBOARD_CANDIDATE" ]; then
    echo "result=PASS_D4_KEYBOARD_CANDIDATE_NOT_D6"
    exit 0
fi

if [ "$CANDIDATE_DOWNSTREAM" = yes ] ||
        [ "$CANDIDATE_HID" = yes ] ||
        [ "$CANDIDATE_INPUT" = yes ] ||
        [ "$CANDIDATE_USB_COMM_TRUE" = yes ]; then
    echo "result=PASS_MAX77759_USB_DELTA_NOT_D6"
    exit 0
fi

if [ "$CANDIDATE_VERDICT" = "$BASELINE_VERDICT" ]; then
    echo "result=FAIL_MATCHES_BASELINE_SPLIT"
    exit 3
fi

echo "result=REVIEW_REQUIRED_UNCLASSIFIED_USB_DELTA_NOT_D6"
exit 0
