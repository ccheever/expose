#!/bin/bash
# Expose OS - classify retained N-PINK volatile keyboard-run evidence.
# @ref LLP 0120#what-d6-does-and-does-not-mean - the volatile keyboard run cannot satisfy persistence gates by itself.
# @ref LLP 0134#n-pink - Pink installed-boot phone work remains attended; this only intakes retained evidence.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/intake-n-pink-volatile-keyboard-result.sh [options]

Classifies the latest retained evidence collected for
n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010. This script is host-only: it reads
collector/review summaries and optional operator visual classification. It does
not run adb, fastboot, flash, reboot, service tooling, or any phone probe.

Options:
  --collector-summary FILE       Collector summary.txt to inspect.
                                 Default: latest under $EXPOSE_BUILD_ROOT/.../n-pink-volatile-evidence.
  --collector-root DIR           Root to search when --collector-summary is omitted.
                                 Default: $EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-evidence.
  --output-dir DIR               Directory for the intake summary.
                                 Default: $EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-intake/$STAMP.
  --operator-result RESULT       Operator visual result. Default: unknown.
                                 Values: unknown, no-expose, d3-drm,
                                 d6-shell-no-keyboard,
                                 d6-shell-keyboard-pass, restore-failure.
  -h, --help                     Show this help.

Exit status:
  0  Host evidence and operator classification support moving to the next gate.
  3  Evidence is absent or operator visual classification is still required.
  4  Evidence exists but blocks the N-PINK volatile route.
  1  Input/read error.
  2  Bad command-line usage.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

COLLECTOR_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-evidence"
OUTPUT_DIR="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-volatile-intake/$STAMP"
COLLECTOR_SUMMARY=""
OPERATOR_RESULT=unknown

EXPECTED_LABEL="${N_PINK_VOLATILE_LABEL:-n-pink-current-keyboard-shell-volatile-sgm-usbclosure-displayfallback-xr24-trace-brightness-010}"
EXPECTED_SERIAL="003163628001520"
EXPECTED_PROBE_SHA="${N_PINK_VOLATILE_SHA256:-4a2cecd4472487fa89370c01b7c8f3cd0f8429d70f860c679b4a7791ca0d31c8}"
EXPECTED_SCREEN="EXPOSE D6 SHELL"
EXPECTED_COMMANDS="STATUS;MARK PINKD6;READMARK;DONE"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --collector-summary)
            [ "$#" -ge 2 ] || { echo "ERROR: --collector-summary requires a value." >&2; exit 2; }
            COLLECTOR_SUMMARY="$2"
            shift 2
            ;;
        --collector-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --collector-root requires a value." >&2; exit 2; }
            COLLECTOR_ROOT="$2"
            shift 2
            ;;
        --output-dir)
            [ "$#" -ge 2 ] || { echo "ERROR: --output-dir requires a value." >&2; exit 2; }
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --operator-result)
            [ "$#" -ge 2 ] || { echo "ERROR: --operator-result requires a value." >&2; exit 2; }
            OPERATOR_RESULT="$2"
            shift 2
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

case "$OPERATOR_RESULT" in
    unknown|no-expose|d3-drm|d6-shell-no-keyboard|d6-shell-keyboard-pass|restore-failure)
        ;;
    *)
        echo "ERROR: unsupported --operator-result: $OPERATOR_RESULT" >&2
        usage
        exit 2
        ;;
esac

summary_value() {
    local key="$1"
    local file="$2"

    if [ ! -f "$file" ]; then
        return
    fi

    awk -v key="$key" '
        BEGIN { prefix = key "=" }
        {
            sub(/^\357\273\277/, "")
            sub(/\r$/, "")
            if (index($0, prefix) == 1) {
                print substr($0, length(prefix) + 1)
                found = 1
                exit
            }
        }
        END {
            if (!found) {
                print ""
            }
        }
    ' "$file"
}

latest_collector_summary() {
    if [ ! -d "$COLLECTOR_ROOT" ]; then
        return
    fi

    find "$COLLECTOR_ROOT" -mindepth 2 -maxdepth 2 -type f -name summary.txt 2>/dev/null |
        sort |
        tail -1
}

write_summary() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

if [ -z "$COLLECTOR_SUMMARY" ]; then
    COLLECTOR_SUMMARY="$(latest_collector_summary || true)"
fi

mkdir -p "$OUTPUT_DIR"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
: >"$SUMMARY_FILE"

{
    echo "timestamp_utc=$STAMP"
    echo "repo_root=$REPO_ROOT"
    echo "collector_root=$COLLECTOR_ROOT"
    echo "collector_summary=${COLLECTOR_SUMMARY:-missing}"
    echo "output_dir=$OUTPUT_DIR"
    echo "operator_result=$OPERATOR_RESULT"
    echo "expected_label=$EXPECTED_LABEL"
    echo "expected_serial=$EXPECTED_SERIAL"
    echo "expected_probe_sha256=$EXPECTED_PROBE_SHA"
    echo "expected_screen=$EXPECTED_SCREEN"
    echo "expected_commands=$EXPECTED_COMMANDS"
    echo "d6_claim_allowed=no"
} >>"$SUMMARY_FILE"

if [ -z "$COLLECTOR_SUMMARY" ] || [ ! -f "$COLLECTOR_SUMMARY" ]; then
    write_summary intake_result NO_COLLECTOR_SUMMARY
    write_summary next_action "keep_watcher_running"
    cat "$SUMMARY_FILE"
    exit 3
fi

collector_result="$(summary_value collector_result "$COLLECTOR_SUMMARY")"
collector_label="$(summary_value label "$COLLECTOR_SUMMARY")"
windows_drill_count="$(summary_value windows_volatile_drill_count "$COLLECTOR_SUMMARY")"
windows_zip_count="$(summary_value windows_volatile_zip_count "$COLLECTOR_SUMMARY")"
windows_latest_drill="$(summary_value windows_volatile_latest_drill "$COLLECTOR_SUMMARY")"
windows_latest_zip="$(summary_value windows_volatile_latest_zip "$COLLECTOR_SUMMARY")"
windows_latest_zip_sha="$(summary_value windows_volatile_latest_zip_sha256 "$COLLECTOR_SUMMARY")"
local_zip="$(summary_value local_zip "$COLLECTOR_SUMMARY")"
local_zip_sha="$(summary_value local_zip_sha256 "$COLLECTOR_SUMMARY")"
review_dir="$(summary_value review_dir "$COLLECTOR_SUMMARY")"
review_status="$(summary_value review_status "$COLLECTOR_SUMMARY")"
review_rc="$(summary_value review_rc "$COLLECTOR_SUMMARY")"
review_summary=""

if [ -n "$review_dir" ] && [ -f "$review_dir/summary.txt" ]; then
    review_summary="$review_dir/summary.txt"
fi

review_gap_count=""
drill_summary=""
probe_sha=""
probe_fastboot_ok=""
restore_boot_ok=""
review_expected_serial=""
if [ -n "$review_summary" ]; then
    review_status="${review_status:-$(summary_value status "$review_summary")}"
    review_gap_count="$(summary_value gap_count "$review_summary")"
    drill_summary="$(summary_value drill_summary "$review_summary")"
    review_expected_serial="$(summary_value expected_serial "$review_summary")"
fi

if [ -n "$drill_summary" ] && [ -f "$drill_summary" ]; then
    probe_sha="$(summary_value probe.sha256 "$drill_summary")"
    probe_fastboot_ok="$(summary_value probe_fastboot_ok "$drill_summary")"
    restore_boot_ok="$(summary_value restore_boot_ok "$drill_summary")"
fi

{
    echo "collector_result=${collector_result:-missing}"
    echo "collector_label=${collector_label:-missing}"
    echo "windows_volatile_drill_count=${windows_drill_count:-missing}"
    echo "windows_volatile_latest_drill=$windows_latest_drill"
    echo "windows_volatile_zip_count=${windows_zip_count:-missing}"
    echo "windows_volatile_latest_zip=$windows_latest_zip"
    echo "windows_volatile_latest_zip_sha256=$windows_latest_zip_sha"
    echo "local_zip=$local_zip"
    echo "local_zip_sha256=$local_zip_sha"
    echo "review_dir=$review_dir"
    echo "review_summary=$review_summary"
    echo "review_status=${review_status:-missing}"
    echo "review_rc=${review_rc:-missing}"
    echo "review_gap_count=${review_gap_count:-missing}"
    echo "review_expected_serial=${review_expected_serial:-missing}"
    echo "drill_summary=$drill_summary"
    echo "probe_sha256=${probe_sha:-missing}"
    echo "probe_fastboot_ok=${probe_fastboot_ok:-missing}"
    echo "restore_boot_ok=${restore_boot_ok:-missing}"
} >>"$SUMMARY_FILE"

host_review_ok=no
if [ "${collector_result:-}" = READY ] &&
        [ "${review_status:-}" = passed ] &&
        [ "${review_gap_count:-}" = 0 ] &&
        [ "${probe_sha:-}" = "$EXPECTED_PROBE_SHA" ] &&
        [ "${probe_fastboot_ok:-}" = True ] &&
        [ "${restore_boot_ok:-}" = True ]; then
    host_review_ok=yes
fi
write_summary host_review_ok "$host_review_ok"

if [ "${collector_result:-}" = NO_VOLATILE_DRILL_YET ]; then
    write_summary intake_result NO_VOLATILE_DRILL_YET
    write_summary next_action "keep_watcher_running"
    cat "$SUMMARY_FILE"
    exit 3
fi

if [ "${collector_label:-}" != "$EXPECTED_LABEL" ]; then
    write_summary intake_result WRONG_LABEL
    write_summary next_action "ignore_for_current_volatile_label_and_keep_watcher_running"
    cat "$SUMMARY_FILE"
    exit 4
fi

if [ "${collector_result:-}" = REVIEW_NEEDS_ATTENTION ] ||
        [ "${review_status:-}" = needs-attention ] ||
        [ "$host_review_ok" != yes ]; then
    write_summary intake_result HOST_REVIEW_NEEDS_ATTENTION
    write_summary next_action "inspect_review_gaps_and_recovery_before_next_phone_run"
    cat "$SUMMARY_FILE"
    exit 4
fi

case "$OPERATOR_RESULT" in
    unknown)
        write_summary intake_result HOST_REVIEW_PASSED_OPERATOR_VISUAL_REQUIRED
        write_summary next_action "record_operator_visual_result_for_EXPOSE_D6_SHELL_and_keyboard_sequence"
        cat "$SUMMARY_FILE"
        exit 3
        ;;
    no-expose)
        write_summary intake_result NO_EXPOSE_TEXT_VISIBLE
        write_summary next_action "do_not_run_metadata_candidate_prepare_display_regression_note"
        cat "$SUMMARY_FILE"
        exit 4
        ;;
    d3-drm)
        write_summary intake_result D3_DRM_INSTEAD_OF_D6_SHELL
        write_summary next_action "do_not_run_metadata_candidate_compare_against_photo_positive_060c"
        cat "$SUMMARY_FILE"
        exit 4
        ;;
    d6-shell-no-keyboard)
        write_summary intake_result D6_SHELL_VISIBLE_KEYBOARD_BLOCKED
        write_summary next_action "inspect_usb_topology_before_next_attended_run"
        cat "$SUMMARY_FILE"
        exit 4
        ;;
    restore-failure)
        write_summary intake_result RESTORE_FAILURE_STOP_PHONE_WORK
        write_summary next_action "recover_stock_and_update_board_before_next_phone_run"
        cat "$SUMMARY_FILE"
        exit 4
        ;;
    d6-shell-keyboard-pass)
        write_summary intake_result VOLATILE_KEYBOARD_PASS_D6_STILL_INCOMPLETE
        write_summary next_action "prepare_metadata_rootfs_destructive_gate_after_target_signoff"
        write_summary proven_by_operator "built_in_display_text;keyboard_shell_input"
        write_summary still_missing "rootfs_write_readback;reboot_persistence;power_cycle_persistence;non_operator_reproduction"
        cat "$SUMMARY_FILE"
        exit 0
        ;;
esac
