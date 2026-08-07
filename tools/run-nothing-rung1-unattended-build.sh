#!/usr/bin/env bash
# Build the N-SILVER rung-1 noncredit diagnostic image on the Linux build machine.
#
# This script is deliberately host-only. It creates command guards for Android
# device tools and host module loaders before any build stage begins.
#
# RETIRED for N-SILVER attended runs as of 2026-08-07. Images built here have
# never reached userspace on the phone, while the kernel they produce boots
# correctly under QEMU — so the fault is not in this construction's archive.
# Use the pinned, byte-reproducible acm-163-derived path instead:
#   docs/nothing-acm163-reproducible-build.runbook.md
# The script is kept because its marker/manifest contract and test suite remain
# the reference for the noncredit image class.
# @ref issues/20260807-rung4-initramfs-regression.md — retirement decision and the evidence behind it.
#
# @ref LLP 0118#35-artifact-provenance-rules — Vendor inputs stay external and hash-bound.
# @ref LLP 0126#linux-build-machine — This host has multiple phones; device tools stay guarded.
# @ref LLP 0137#stock-kmi-kernel-module-contract — This stays noncredit, not qualification.

set -Eeuo pipefail
umask 022

readonly EXPECTED_HOSTNAME="ccheever-minisforum-ai-series"
readonly EXACT_COMMIT="fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f"
readonly KERNEL_COMMIT="3637f4904cf55eb3e7eccb9d747d754a4e199740"
readonly GOLDEN_SHA256="0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee"
readonly STOCK_BOOT_SHA256="119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4"
readonly SYSTEM_TRUSTED_KEYS_SHA256="901e3b8b74caa726c418e6b646ac3fa77fcbcd900975e2acc1693e63abababb8"

readonly CLANG_BASENAME="clang-r510928"
readonly CLANG_BUILD_ID="11368308"
readonly EXACT_HOST_GATE_SHA256="2087b4793ce1431e32c0b98f7e47b73c1b233887547f8020ff8c30ca5743e9c2"
readonly DRM_PROBE_SHA256="9766ab3a05116eab79b8e8583be1c14700ec95267cfcbed2695973c3a5da6b65"
readonly KERNEL_OUT_SPACE_MULTIPLIER=2
readonly BUILD_SPACE_MARGIN_GIB=10

usage() {
    cat <<'EOF'
Usage:
  tools/run-nothing-rung1-unattended-build.sh
  tools/run-nothing-rung1-unattended-build.sh \
    --DANGEROUSLY-BUILD-GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY
  tools/run-nothing-rung1-unattended-build.sh \
    --DANGEROUSLY-BUILD-BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-DIAGNOSTIC-ONLY
  tools/run-nothing-rung1-unattended-build.sh --self-test

This script has no interactive mode and accepts no positional arguments.
Required environment variables:
  EXPOSE_COMMIT=<exact 40-hex commit in the pristine local Expose root>
  D3_MODULE_LIST=<absolute reviewed three-field expose-modules TSV>
  D3_MODULE_DIR=<absolute reviewed flat module-closure directory>
  D3_AUX_INPUTS=<absolute reviewed three-field auxiliary-input TSV; may be empty>

It must run as user ccheever on the Minisforum Linux build machine
(ccheever-minisforum-ai-series). It performs no SSH or device action.

The loudly named gate-less option is diagnostic-only. It installs the ordinary
stage0 runtime directly at /expose-init and produces a separately named image
that cannot claim item-12 qualification, DeveloperPixelProof, or pixel credit.

The loudly named built-in-only option is diagnostic-only. It preserves the
ordinary staged payload set/path layout and noncredit_init path, but enables
CONFIG_INITRAMFS_FORCE so the bootloader-supplied installed init_boot ramdisk is
not overlaid. It also cannot claim qualification or pixel credit.
EOF
}

hostname_matches() {
    [ "$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')" = \
        "$(printf '%s' "$2" | tr '[:upper:]' '[:lower:]')" ]
}

plain_local_file() {
    [ -f "$1" ] && [ ! -L "$1" ]
}

nonempty_plain_local_file() {
    [ -s "$1" ] && plain_local_file "$1"
}

run_self_test() {
    local self_test_root="$1"
    local child_work="$self_test_root/work"
    local missing_input="$self_test_root/deliberately-missing-modules.load"
    local child_log="$self_test_root/child.log"
    local child_rc

    : >"$self_test_root/empty-aux-inputs.tsv"
    plain_local_file "$self_test_root/empty-aux-inputs.tsv" || {
        printf 'self-test failed: an empty plain auxiliary plan was rejected\n' >&2
        return 1
    }
    if nonempty_plain_local_file "$self_test_root/empty-aux-inputs.tsv"; then
        printf 'self-test failed: empty auxiliary plan was classified as non-empty\n' >&2
        return 1
    fi

    hostname_matches "ccheever-minisforum-AI-Series" "$EXPECTED_HOSTNAME" || {
        printf 'self-test failed: differently-cased correct hostname was rejected\n' >&2
        return 1
    }
    if hostname_matches "genuinely-different-host" "$EXPECTED_HOSTNAME"; then
        printf 'self-test failed: genuinely different hostname was accepted\n' >&2
        return 1
    fi

    # Named self-test exception: collect the intentionally failing child's rc.
    set +e
    RUNG1_SELF_TEST_CHILD=1 \
        RUNG1_WORK_ROOT="$child_work" \
        EXPOSE_COMMIT=0000000000000000000000000000000000000000 \
        D3_MODULE_LIST="$missing_input" \
        D3_MODULE_DIR="$self_test_root" \
        D3_AUX_INPUTS="$self_test_root/unused-aux-inputs.tsv" \
        bash "${BASH_SOURCE[0]}" >"$child_log" 2>&1
    child_rc=$?
    set -e

    [ "$child_rc" -ne 0 ] || {
        printf 'self-test failed: missing declared input exited zero\n' >&2
        return 1
    }
    if find "$child_work/run/stages" -type f -name '*.complete' -print -quit 2>/dev/null | grep -q .; then
        printf 'self-test failed: a stage was marked complete after a missing input\n' >&2
        return 1
    fi
    [ -s "$child_work/run/nothing-rung1-unattended-report.json" ] || {
        printf 'self-test failed: failure report was not written\n' >&2
        return 1
    }
    if ! python3 - "$child_work/run/nothing-rung1-unattended-report.json" "$child_rc" <<'PY'
import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
expected_rc = int(sys.argv[2])
if report.get("exit_code") != expected_rc:
    raise SystemExit("self-test failure report has the wrong exit code")
preflight = next(row for row in report["stages"] if row.get("stage") == "preflight")
if preflight.get("outcome") != "failed" or "deliberately-missing" not in preflight.get("detail", ""):
    raise SystemExit("self-test failure report does not identify the missing declared input")
PY
    then
        return 1
    fi
    printf 'unattended runner fail-closed self-test passed\n'
}

BUILD_GATELESS_NONCREDIT_INIT_DIAGNOSTIC_ONLY=0
BUILD_BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY=0
# @ref docs/nothing-rung1-boot-failure-investigation.md#the-banner-is-the-second-pass — the terminal banner begins the bootloader initrd overlay.
case "${1:-}" in
    -h|--help)
        usage
        exit 0
        ;;
    --self-test)
        SELF_TEST_ROOT="$(mktemp -d /tmp/expose-rung1-unattended-self-test.XXXXXX)"
        readonly SELF_TEST_ROOT
        if run_self_test "$SELF_TEST_ROOT"; then
            rm -rf -- "$SELF_TEST_ROOT"
            exit 0
        fi
        printf 'self-test artifacts retained at %s\n' "$SELF_TEST_ROOT" >&2
        exit 1
        ;;
    --DANGEROUSLY-BUILD-GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY)
        BUILD_GATELESS_NONCREDIT_INIT_DIAGNOSTIC_ONLY=1
        ;;
    --DANGEROUSLY-BUILD-BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-DIAGNOSTIC-ONLY)
        BUILD_BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY=1
        ;;
    '') ;;
    *)
        usage >&2
        exit 2
        ;;
esac

readonly BUILD_GATELESS_NONCREDIT_INIT_DIAGNOSTIC_ONLY
readonly BUILD_BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY
if [ "$BUILD_BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" = "1" ]; then
    readonly BUILD_MODE="builtin-only-no-installed-initboot-overlay-diagnostic-only"
    readonly ARTIFACT_NAME="n-silver-rung1-exact-touch-v1-builtin-only-no-installed-initboot-overlay-diagnostic-only-noncredit-diagnostic"
    readonly PROBE_TAG="n-silver-rung1-exact-touch-v1-builtin-only-noncredit"
    readonly IMAGE_CLASS="noncredit-diagnostic"
    readonly ASSEMBLER_VALIDATE_COMMAND="validate-builtin-only-no-installed-initboot-overlay-diagnostic-only"
    readonly ASSEMBLER_ASSEMBLE_COMMAND="assemble-builtin-only-no-installed-initboot-overlay-diagnostic-only"
    readonly COMPARISON_POLICY_BASENAME="acm-163-builtin-only-no-installed-initboot-overlay-diagnostic-only-comparison-policy.json"
    readonly OUTPUT_FILENAME="${ARTIFACT_NAME}.BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-DIAGNOSTIC-ONLY.boot.img"
    readonly DEFAULT_WORK_ROOT="/home/ccheever/n-silver-rung1/unattended-build-builtin-only-no-installed-initboot-overlay-diagnostic-only"
elif [ "$BUILD_GATELESS_NONCREDIT_INIT_DIAGNOSTIC_ONLY" = "1" ]; then
    readonly BUILD_MODE="gateless-noncredit-init-diagnostic-only"
    readonly ARTIFACT_NAME="n-silver-rung1-exact-touch-v1-gateless-noncredit-init-diagnostic-only-noncredit-diagnostic"
    readonly PROBE_TAG="n-silver-rung1-exact-touch-v1-gateless-noncredit"
    readonly IMAGE_CLASS="noncredit-diagnostic"
    readonly ASSEMBLER_VALIDATE_COMMAND="validate-gateless-noncredit-init-diagnostic-only"
    readonly ASSEMBLER_ASSEMBLE_COMMAND="assemble-gateless-noncredit-init-diagnostic-only"
    readonly COMPARISON_POLICY_BASENAME="acm-163-gateless-noncredit-init-diagnostic-only-comparison-policy.json"
    readonly OUTPUT_FILENAME="${ARTIFACT_NAME}.GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY.boot.img"
    readonly DEFAULT_WORK_ROOT="/home/ccheever/n-silver-rung1/unattended-build-gateless-noncredit-init-diagnostic-only"
else
    readonly BUILD_MODE="ordinary-noncredit-diagnostic"
    readonly ARTIFACT_NAME="n-silver-rung1-exact-touch-v1-noncredit-diagnostic"
    readonly PROBE_TAG="n-silver-rung1-exact-touch-v1-noncredit"
    readonly IMAGE_CLASS="noncredit-diagnostic"
    readonly ASSEMBLER_VALIDATE_COMMAND="validate"
    readonly ASSEMBLER_ASSEMBLE_COMMAND="assemble"
    readonly COMPARISON_POLICY_BASENAME="acm-163-comparison-policy.json"
    readonly OUTPUT_FILENAME="${ARTIFACT_NAME}.noncredit-diagnostic.boot.img"
    readonly DEFAULT_WORK_ROOT="/home/ccheever/n-silver-rung1/unattended-build"
fi
readonly SCRIPT_VERSION="nothing-rung1-unattended-v9-${BUILD_MODE}"

readonly SELF_TEST_CHILD="${RUNG1_SELF_TEST_CHILD:-0}"

WORK_ROOT="${RUNG1_WORK_ROOT:-$DEFAULT_WORK_ROOT}"
case "$WORK_ROOT" in
    /home/ccheever/*) ;;
    /tmp/expose-rung1-unattended-self-test.*/work)
        [ "$SELF_TEST_CHILD" = "1" ] || {
            echo "ERROR: temporary RUNG1_WORK_ROOT is reserved for --self-test" >&2
            exit 2
        }
        ;;
    *)
        echo "ERROR: RUNG1_WORK_ROOT must be below /home/ccheever" >&2
        exit 2
        ;;
esac

readonly WORK_ROOT
readonly RUN_ROOT="$WORK_ROOT/run"
readonly LOG_DIR="$WORK_ROOT/logs"
readonly LOG_FILE="$LOG_DIR/commands.utc.log"
readonly STAGE_DIR="$RUN_ROOT/stages"
readonly EVIDENCE_DIR="$RUN_ROOT/evidence"
readonly ATTEMPT_ROOT="$RUN_ROOT/failed-attempts"
readonly REPORT_FILE="$RUN_ROOT/nothing-rung1-unattended-report.json"
readonly GUARD_BIN="$WORK_ROOT/forbidden-command-guards"

readonly EXPOSE_ROOT="${EXPOSE_ROOT:-/home/ccheever/n-silver-rung1/expose}"
readonly EXACT_ROOT="${EXACT_ROOT:-/home/ccheever/n-silver-rung1/exact-fc8775a}"
readonly KERNEL_BASE_DIR="${KERNEL_BASE_DIR:-/home/ccheever/expose-build/kernel/android-common-6.6-2025-07_r10}"
readonly CLANG_DIR="${CLANG_DIR:-/home/ccheever/expose-build/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928}"
readonly MUSL_CC="${MUSL_CC:-/home/ccheever/n-silver-rung1/bin/aarch64-linux-musl-gcc}"

readonly KERNEL_OUT="${KERNEL_OUT:-/home/ccheever/expose-build/kernel/out/android-common-6.6-2025-07_r10-bootimg-d6-silver-drm-rm69260-mode120-svblscale-acm-151}"
readonly KERNEL_CONFIG="${KERNEL_CONFIG:-$KERNEL_OUT/.config}"
readonly ABI_SYMLIST="${ABI_SYMLIST:-$KERNEL_OUT/abi_symbollist.raw}"
readonly VENDOR_ARCHIVE="${VENDOR_ARCHIVE:-/home/ccheever/expose-build/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635}"
readonly STOCK_BOOT="${STOCK_BOOT:-$VENDOR_ARCHIVE/image-boot/boot.img}"
readonly GOLDEN_IMAGE="${GOLDEN_IMAGE:-/home/ccheever/vblank-run/exactphone163.img}"
readonly SYSTEM_TRUSTED_KEYS="${SYSTEM_TRUSTED_KEYS:-/home/ccheever/expose-build/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem}"
readonly D3_MODULE_LIST="${D3_MODULE_LIST:-}"
readonly D3_MODULE_DIR="${D3_MODULE_DIR:-}"
readonly D3_AUX_INPUTS="${D3_AUX_INPUTS:-}"
readonly PREBUILT_EXACT_HOST_GATE="${PREBUILT_EXACT_HOST_GATE:-/home/ccheever/n-silver-rung1/bin/expose-exact-native-host-gate}"
readonly PREBUILT_DRM_PROBE="${PREBUILT_DRM_PROBE:-/home/ccheever/n-silver-rung1/bin/expose-drm-probe}"

readonly LEAF_ROOT="$RUN_ROOT/leaf"
readonly LEAF_KERNEL_OUT="$LEAF_ROOT/acm-151-kernel-out-working-copy"
readonly ARTIFACT_DIR="$LEAF_ROOT/artifacts"
readonly MODULE_DIR="$LEAF_ROOT/modules"
readonly D3_MATERIALIZED_DIR="$LEAF_ROOT/d3-modules"
readonly DECLARED_MANIFEST="$RUN_ROOT/noncredit-declared-inputs.json"
readonly INPUT_PLAN="$RUN_ROOT/initramfs-inputs.tsv"
readonly OUTPUT_DIR="$RUN_ROOT/noncredit-image-output"
readonly CANDIDATE_IMAGE="$OUTPUT_DIR/$OUTPUT_FILENAME"
readonly COMPARISON_JSON="$RUN_ROOT/acm-163-structural-comparison.json"

mkdir -p "$LOG_DIR" "$STAGE_DIR" "$EVIDENCE_DIR" "$ATTEMPT_ROOT"

exec 9>"$WORK_ROOT/run.lock"
if [ "$SELF_TEST_CHILD" != "1" ] && ! flock -n 9; then
    echo "ERROR: another rung-1 unattended run holds $WORK_ROOT/run.lock" >&2
    exit 3
fi

exec 19>>"$LOG_FILE"
export BASH_XTRACEFD=19
if [ "$SELF_TEST_CHILD" = "1" ]; then
    exec >>"$LOG_FILE" 2>&1
else
    exec > >(tee -a "$LOG_FILE") 2>&1
fi
export PS4='+ utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) rc=$? ${BASH_SOURCE##*/}:${LINENO}: '

CURRENT_STAGE="bootstrap"
FINAL_EXIT=0
ERROR_REPORTED=0
FAILURE_DETAIL=""

export REPORT_FILE RUN_ROOT STAGE_DIR EVIDENCE_DIR LOG_FILE SCRIPT_VERSION BUILD_MODE
export CURRENT_STAGE FINAL_EXIT

utc_now() {
    date -u +%Y-%m-%dT%H:%M:%SZ
}

log() {
    printf '%s stage=%s %s\n' "$(utc_now)" "$CURRENT_STAGE" "$*"
}

die() {
    FAILURE_DETAIL="$*"
    log "FAILED: $*"
    return 1
}

require_env() {
    local name="$1"
    if [ -z "${!name:-}" ]; then
        die "required environment variable is empty: $name"
    fi
}

require_command() {
    local name="$1"
    command -v "$name" >/dev/null 2>&1 || die "required command is missing: $name"
}

require_absolute_path_var() {
    local name="$1"
    local value="${!name:-}"
    case "$value" in
        /*) ;;
        *) die "$name must be an absolute path" ;;
    esac
    case "$value" in
        *$'\n'*|*$'\r'*|*$'\t'*) die "$name contains a forbidden control character" ;;
    esac
}

write_status() {
    local stage="$1"
    local outcome="$2"
    local detail="$3"
    local exit_code="${4:-0}"
    local target="$STAGE_DIR/$stage.status"
    local temporary="$target.tmp.$$"
    {
        printf 'stage=%s\n' "$stage"
        printf 'outcome=%s\n' "$outcome"
        printf 'exit_code=%s\n' "$exit_code"
        printf 'updated_at_utc=%s\n' "$(utc_now)"
        printf 'detail=%s\n' "${detail//$'\n'/ }"
    } >"$temporary"
    mv "$temporary" "$target"
    sync "$target"
}

stage_outputs_valid() {
    local stage="$1"
    case "$stage" in
        preflight) preflight_check ;;
        toolchains) toolchains_check ;;
        sources) sources_check ;;
        inputs) inputs_check ;;
        leaf) leaf_check ;;
        assembly) assembly_check ;;
        comparison) comparison_check ;;
        summary) summary_check ;;
        *) die "stage has no declared output validator: $stage" ;;
    esac
}

mark_complete() {
    local stage="$1"
    local evidence="$2"
    local detail="${3:-complete}"
    local marker="$STAGE_DIR/$stage.complete"
    local evidence_sha
    [ -s "$evidence" ] || die "refusing to complete $stage: evidence is missing or empty: $evidence"
    stage_outputs_valid "$stage" || die "refusing to complete $stage: declared outputs did not validate"
    evidence_sha="$(sha256sum "$evidence" | awk '{print $1}')"
    printf '%s %s %s\n' "$SCRIPT_VERSION" "$evidence_sha" "$evidence" >"$marker.tmp.$$"
    mv "$marker.tmp.$$" "$marker"
    write_status "$stage" "complete" "$detail" 0
}

completion_evidence_valid() {
    local stage="$1"
    local marker="$STAGE_DIR/$stage.complete"
    local recorded_version expected path actual
    [ -s "$marker" ] || return 1
    read -r recorded_version expected path <"$marker" || return 1
    [ "$recorded_version" = "$SCRIPT_VERSION" ] || return 1
    [ -s "$path" ] || return 1
    actual="$(sha256sum "$path" | awk '{print $1}')"
    [ "$actual" = "$expected" ]
}

archive_partial() {
    local path="$1"
    local label="$2"
    local archived
    if [ -e "$path" ]; then
        archived="$ATTEMPT_ROOT/${label}-$(date -u +%Y%m%dT%H%M%SZ)-$$"
        log "preserving incomplete path=$path as=$archived"
        mv "$path" "$archived"
    fi
}

generate_report() {
    mkdir -p "$RUN_ROOT"
    export CURRENT_STAGE FINAL_EXIT
    if ! python3 - <<'PY'
import hashlib
import json
import os
from pathlib import Path

report_path = Path(os.environ["REPORT_FILE"])
run_root = Path(os.environ["RUN_ROOT"])
stage_dir = Path(os.environ["STAGE_DIR"])
evidence_dir = Path(os.environ["EVIDENCE_DIR"])

def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def parse_status(path: Path) -> dict[str, object]:
    result: dict[str, object] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        if separator:
            result[key] = value
    return result

status_by_stage = {
    row.get("stage"): row
    for row in (parse_status(path) for path in sorted(stage_dir.glob("*.status")))
}
stages = []
for name in ("preflight", "toolchains", "sources", "inputs", "leaf", "assembly", "comparison", "summary"):
    stages.append(status_by_stage.get(name, {"stage": name, "outcome": "not-started"}))
if "complete" in status_by_stage:
    stages.append(status_by_stage["complete"])
artifacts = []
artifact_hashes = []
hash_lists = [
    run_root / "leaf" / "leaf-artifacts.sha256",
    run_root / "candidate-image.sha256",
]
for path in hash_lists:
    if path.is_file():
        artifacts.append({"path": str(path), "sha256": sha(path), "size": path.stat().st_size})

for path in (run_root / "leaf" / "leaf-artifacts.sha256", run_root / "candidate-image.sha256"):
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            digest, separator, artifact_path = line.partition("  ")
            if separator and len(digest) == 64:
                artifact_hashes.append({"path": artifact_path, "sha256": digest})

for path in (
    run_root / "noncredit-declared-inputs.json",
    run_root / "acm-163-structural.json",
    run_root / "candidate-structural-readback.json",
    run_root / "acm-163-structural-comparison.json",
):
    if path.is_file():
        artifacts.append({"path": str(path), "sha256": sha(path), "size": path.stat().st_size})

comparison = None
comparison_path = run_root / "acm-163-structural-comparison.json"
if comparison_path.is_file():
    try:
        raw = json.loads(comparison_path.read_text(encoding="utf-8"))
        comparison = {
            "equivalent": raw.get("equivalent"),
            "explained_differences": raw.get("explained_differences", []),
            "unexplained_differences": raw.get("unexplained_differences", []),
            "unused_explanations": raw.get("unused_explanations", []),
        }
    except Exception as exc:  # keep the failure report writable
        comparison = {"report_parse_error": str(exc)}

substitution = None
substitution_path = evidence_dir / "acm-151-substitution.txt"
if substitution_path.is_file():
    substitution = parse_status(substitution_path)

report = {
    "schema_version": 1,
    "script_version": os.environ["SCRIPT_VERSION"],
    "build_mode": os.environ["BUILD_MODE"],
    "generated_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
    "current_stage": os.environ["CURRENT_STAGE"],
    "exit_code": int(os.environ["FINAL_EXIT"]),
    "log": os.environ["LOG_FILE"],
    "stages": stages,
    "authorized_substitution": substitution,
    "artifact_manifests_and_reports": artifacts,
    "artifact_hashes": artifact_hashes,
    "comparison": comparison,
}
temporary = report_path.with_suffix(report_path.suffix + ".tmp")
temporary.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
temporary.replace(report_path)
PY
    then
        log "FAILED: report generator crashed"
        return 1
    fi
    [ -s "$REPORT_FILE" ] || {
        log "FAILED: report generator did not write a non-empty report: $REPORT_FILE"
        return 1
    }
    sync "$REPORT_FILE"
}

on_error() {
    local rc="$1"
    local line="$2"
    local command="$3"
    local detail="line=$line command=$command"
    trap - ERR
    # Reporting is best-effort after the fatal rc is already preserved below.
    set +e
    [ "$rc" -ne 0 ] || rc=1
    FINAL_EXIT="$rc"
    ERROR_REPORTED=1
    if [ -n "$FAILURE_DETAIL" ]; then
        detail="$FAILURE_DETAIL; $detail"
    fi
    log "FAILED rc=$rc $detail"
    write_status "$CURRENT_STAGE" "failed" "$detail" "$rc"
    generate_report || log "failure report could not be written"
    exit "$rc"
}

on_exit() {
    local rc="$1"
    local report_ok=1
    trap - ERR EXIT
    # EXIT cleanup must finish the report and then explicitly exit with final rc.
    set +e
    if [ "$rc" -eq 0 ] && ! final_deliverables_valid; then
        rc=1
        ERROR_REPORTED=1
        CURRENT_STAGE="complete"
        log "FAILED: refusing a zero exit without a non-empty candidate image and genuine comparison report"
        write_status complete "failed" \
            "final deliverables are missing, empty, or did not validate" "$rc"
    fi
    FINAL_EXIT="$rc"
    if [ "$rc" -ne 0 ] && [ "$ERROR_REPORTED" -eq 0 ]; then
        write_status "$CURRENT_STAGE" "failed" "process exited without an ERR trap" "$rc"
    fi
    generate_report || report_ok=0
    if [ "$report_ok" -eq 0 ]; then
        rc=1
        FINAL_EXIT=1
        ERROR_REPORTED=1
        write_status "$CURRENT_STAGE" "failed" "final report generation failed" "$rc"
        log "FAILED: final report is absent because report generation failed"
    fi
    log "EXIT rc=$rc report=$REPORT_FILE log=$LOG_FILE"
    exit "$rc"
}

trap 'on_error $? $LINENO "$BASH_COMMAND"' ERR
trap 'on_exit $?' EXIT

make_forbidden_guards() {
    mkdir -p "$GUARD_BIN"
    local guard="$GUARD_BIN/expose-forbidden-host-command"
    if [ ! -x "$guard" ]; then
        cat >"$guard.tmp.$$" <<'EOF'
#!/usr/bin/env bash
printf 'FORBIDDEN: %s may not run in the rung-1 unattended build\n' "${0##*/}" >&2
exit 126
EOF
        chmod 0755 "$guard.tmp.$$"
        mv "$guard.tmp.$$" "$guard"
    fi
    local name
    for name in adb fastboot insmod modprobe lsmod; do
        ln -sfn expose-forbidden-host-command "$GUARD_BIN/$name"
    done
    export PATH="$GUARD_BIN:$PATH"
    export ANDROID_SERIAL="FORBIDDEN-RUNG1-BUILD"
    export FASTBOOT_SERIAL="FORBIDDEN-RUNG1-BUILD"
}

make_forbidden_guards
export GIT_TERMINAL_PROMPT=0
set -x

run_stage() {
    local stage="$1"
    local check_function="$2"
    local body_function="$3"
    CURRENT_STAGE="$stage"
    log "BEGIN"
    if [ "$stage" = "preflight" ]; then
        write_status "$stage" "running" "stage started" 0
        "$body_function"
        log "END success"
        return 0
    fi
    if completion_evidence_valid "$stage"; then
        if "$check_function"; then
            write_status "$stage" "skipped-complete" "recorded outputs and hashes revalidated" 0
            log "SKIP recorded outputs revalidated"
            return 0
        fi
        archive_partial "$STAGE_DIR/$stage.complete" "$stage-invalid-completion-marker"
        die "completion marker exists but recorded outputs no longer validate"
    fi
    if [ -e "$STAGE_DIR/$stage.complete" ]; then
        archive_partial "$STAGE_DIR/$stage.complete" "$stage-invalid-completion-marker"
    fi
    write_status "$stage" "running" "stage started" 0
    "$body_function"
    log "END success"
}

preflight_check() {
    [ -s "$EVIDENCE_DIR/preflight.txt" ]
}

preflight_body() {
    local name
    for name in EXPOSE_COMMIT D3_MODULE_LIST D3_MODULE_DIR D3_AUX_INPUTS; do
        require_env "$name"
    done
    [[ "$EXPOSE_COMMIT" =~ ^[0-9a-f]{40}$ ]] || die "EXPOSE_COMMIT must be exact lowercase 40-hex"
    for name in EXPOSE_ROOT EXACT_ROOT KERNEL_BASE_DIR KERNEL_OUT KERNEL_CONFIG \
        ABI_SYMLIST VENDOR_ARCHIVE STOCK_BOOT GOLDEN_IMAGE SYSTEM_TRUSTED_KEYS \
        D3_MODULE_LIST D3_MODULE_DIR D3_AUX_INPUTS CLANG_DIR MUSL_CC \
        PREBUILT_EXACT_HOST_GATE PREBUILT_DRM_PROBE; do
        require_absolute_path_var "$name"
    done
    local vendor_modules_relative="${VENDOR_DLKM_RELATIVE:-vendor_dlkm/lib/modules}"
    case "$vendor_modules_relative" in /*|*..*) die "VENDOR_DLKM_RELATIVE must be a safe relative path" ;; esac

    for name in awk bash basename cmp cp cpio cut df du file find flock git grep \
        gzip hostname id install jq ln make mkdir mv nproc python3 readelf sed \
        sha256sum sort stat sync tar tee tr \
        uname wc xargs; do
        require_command "$name"
    done
    command -v aarch64-linux-gnu-gcc >/dev/null 2>&1 || \
        die "aarch64-linux-gnu-gcc is missing; local build provisioning is incomplete"

    local observed_hostname free_kib kernel_out_kib required_kib margin_kib
    local free_gib kernel_out_gib required_gib
    [ "$(id -un)" = "ccheever" ] || die "run as ccheever, not $(id -un)"
    observed_hostname="$(hostname -s)"
    hostname_matches "$observed_hostname" "$EXPECTED_HOSTNAME" || \
        die "wrong host: expected $EXPECTED_HOSTNAME, got $observed_hostname"
    [ "$(command -v adb)" = "$GUARD_BIN/adb" ]
    [ "$(command -v fastboot)" = "$GUARD_BIN/fastboot" ]
    [ "$(command -v insmod)" = "$GUARD_BIN/insmod" ]
    [ "$(command -v modprobe)" = "$GUARD_BIN/modprobe" ]

    for name in KERNEL_CONFIG ABI_SYMLIST STOCK_BOOT GOLDEN_IMAGE \
        SYSTEM_TRUSTED_KEYS D3_MODULE_LIST MUSL_CC \
        PREBUILT_EXACT_HOST_GATE PREBUILT_DRM_PROBE; do
        nonempty_plain_local_file "${!name}" || die "$name is not a non-empty plain local file: ${!name}"
    done
    # @ref docs/nothing-rung1-n-silver-build-manifest.md#pinned-inputs — zero rows is a reviewed auxiliary plan.
    plain_local_file "$D3_AUX_INPUTS" || \
        die "D3_AUX_INPUTS is not a plain local file (an empty file is allowed): $D3_AUX_INPUTS"
    for name in EXPOSE_ROOT EXACT_ROOT KERNEL_BASE_DIR KERNEL_OUT \
        VENDOR_ARCHIVE D3_MODULE_DIR CLANG_DIR; do
        [ -d "${!name}" ] && [ ! -L "${!name}" ] || die "$name is not a local directory: ${!name}"
    done
    [ -d "$VENDOR_ARCHIVE/$vendor_modules_relative" ] || \
        die "vendor module directory is absent: $vendor_modules_relative"

    kernel_out_kib="$(du -sk -- "$KERNEL_OUT" | awk '{print $1}')"
    free_kib="$(df -Pk /home/ccheever | awk 'NR == 2 {print $4}')"
    [[ "$kernel_out_kib" =~ ^[0-9]+$ ]] || die "could not measure KERNEL_OUT disk usage: $KERNEL_OUT"
    [[ "$free_kib" =~ ^[0-9]+$ ]] || die "could not measure free space under /home/ccheever"
    margin_kib="$(( BUILD_SPACE_MARGIN_GIB * 1024 * 1024 ))"
    required_kib="$(( KERNEL_OUT_SPACE_MULTIPLIER * kernel_out_kib + margin_kib ))"
    kernel_out_gib="$(awk -v kib="$kernel_out_kib" 'BEGIN {printf "%.2f", kib / 1048576}')"
    free_gib="$(awk -v kib="$free_kib" 'BEGIN {printf "%.2f", kib / 1048576}')"
    required_gib="$(awk -v kib="$required_kib" 'BEGIN {printf "%.2f", kib / 1048576}')"
    [ "$free_kib" -ge "$required_kib" ] || die \
        "insufficient free space under /home/ccheever: KERNEL_OUT measured ${kernel_out_kib} KiB (${kernel_out_gib} GiB), available ${free_kib} KiB (${free_gib} GiB), required ${required_kib} KiB (${required_gib} GiB) = ${KERNEL_OUT_SPACE_MULTIPLIER}x KERNEL_OUT for its working copy and kernel-output growth + ${BUILD_SPACE_MARGIN_GIB} GiB for other build outputs, initramfs, final image, and margin"

    {
        printf 'script_version=%s\n' "$SCRIPT_VERSION"
        printf 'build_mode=%s\n' "$BUILD_MODE"
        printf 'noncredit_init_interposed=%s\n' \
            "$([ "$BUILD_GATELESS_NONCREDIT_INIT_DIAGNOSTIC_ONLY" = "1" ] && printf false || printf true)"
        printf 'builtin_initramfs_force=%s\n' \
            "$([ "$BUILD_BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" = "1" ] && printf true || printf false)"
        printf 'bootloader_initrd_overlay=%s\n' \
            "$([ "$BUILD_BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY" = "1" ] && printf false || printf true)"
        printf 'started_at_utc=%s\n' "$(utc_now)"
        printf 'hostname=%s\n' "$observed_hostname"
        printf 'machine_id_sha256=%s\n' "$(sha256sum /etc/machine-id | awk '{print $1}')"
        printf 'kernel=%s\n' "$(uname -srmo)"
        printf 'free_kib_home=%s\n' "$free_kib"
        printf 'kernel_out_kib=%s\n' "$kernel_out_kib"
        printf 'kernel_out_space_multiplier=%s\n' "$KERNEL_OUT_SPACE_MULTIPLIER"
        printf 'build_space_margin_gib=%s\n' "$BUILD_SPACE_MARGIN_GIB"
        printf 'required_free_kib=%s\n' "$required_kib"
        printf 'disk_requirement=%sx KERNEL_OUT for its working copy and kernel-output growth + %s GiB for other build outputs, initramfs, final image, and margin\n' \
            "$KERNEL_OUT_SPACE_MULTIPLIER" "$BUILD_SPACE_MARGIN_GIB"
        printf 'stdin_is_tty=%s\n' "$([ -t 0 ] && printf yes || printf no)"
        printf 'device_command_guards=%s\n' "$GUARD_BIN"
        printf 'network_actions=forbidden-by-runner-design\n'
        aarch64-linux-gnu-gcc --version | sed -n '1p'
    } >"$EVIDENCE_DIR/preflight.txt"
    mark_complete preflight "$EVIDENCE_DIR/preflight.txt" "Minisforum identity, local inputs, disk, and command guards verified"
}

toolchains_check() {
    [ -x "$MUSL_CC" ] || return 1
    [ -x "$CLANG_DIR/bin/clang" ] || return 1
    [ -s "$EVIDENCE_DIR/toolchains.sha256" ] || return 1
    [ -s "$EVIDENCE_DIR/toolchain-versions.txt" ] || return 1
    "$CLANG_DIR/bin/clang" --version | grep -Fq "Android ($CLANG_BUILD_ID" || return 1
    "$CLANG_DIR/bin/clang" --version | grep -Fq "$CLANG_BASENAME" || return 1
    sha256sum -c "$EVIDENCE_DIR/toolchains.sha256" >/dev/null
}

toolchains_body() {
    [ -x "$MUSL_CC" ] || die "provisioned Zig 0.13.0 musl shim is missing: $MUSL_CC"
    [ -x "$CLANG_DIR/bin/clang" ] || die "provisioned Android clang is missing: $CLANG_DIR/bin/clang"
    "$CLANG_DIR/bin/clang" --version | grep -Fq "Android ($CLANG_BUILD_ID" || \
        die "provisioned clang build ID is not $CLANG_BUILD_ID"
    "$CLANG_DIR/bin/clang" --version | grep -Fq "$CLANG_BASENAME" || \
        die "provisioned clang revision is not $CLANG_BASENAME"
    {
        sha256sum "$MUSL_CC"
        sha256sum "$CLANG_DIR/bin/clang"
    } >"$EVIDENCE_DIR/toolchains.sha256"
    {
        "$MUSL_CC" --version | sed -n '1,3p'
        "$CLANG_DIR/bin/clang" --version | sed -n '1,4p'
        printf 'rust_link_flags=-C link-self-contained=no\n'
        printf 'cc_rs_target_flag_policy=shim-strips-caller-supplied---target\n'
    } >"$EVIDENCE_DIR/toolchain-versions.txt"
    toolchains_check
    mark_complete toolchains "$EVIDENCE_DIR/toolchains.sha256" "Provisioned local Zig shim and Android clang verified; no download performed"
}

sources_check() {
    [ -s "$EVIDENCE_DIR/sources.sha256" ] || return 1
    [ -s "$EVIDENCE_DIR/source-identities.txt" ] || return 1
    [ "$(git -C "$EXPOSE_ROOT" rev-parse HEAD)" = "$EXPOSE_COMMIT" ] || return 1
    [ "$(git -C "$EXACT_ROOT" rev-parse HEAD)" = "$EXACT_COMMIT" ] || return 1
    [ -z "$(git -C "$EXPOSE_ROOT" status --porcelain --untracked-files=all)" ] || return 1
    [ -z "$(git -C "$EXACT_ROOT" status --porcelain --untracked-files=all)" ] || return 1
    sha256sum -c "$EVIDENCE_DIR/sources.sha256" >/dev/null
}

sources_body() {
    [ "$(git -C "$EXPOSE_ROOT" rev-parse HEAD)" = "$EXPOSE_COMMIT" ] || \
        die "local Expose checkout is not at EXPOSE_COMMIT"
    [ "$(git -C "$EXACT_ROOT" rev-parse HEAD)" = "$EXACT_COMMIT" ] || \
        die "local Exact checkout is not at the pinned commit"
    [ -z "$(git -C "$EXPOSE_ROOT" status --porcelain --untracked-files=all)" ] || \
        die "local Expose checkout is dirty"
    [ -z "$(git -C "$EXACT_ROOT" status --porcelain --untracked-files=all)" ] || \
        die "local Exact checkout is dirty"
    {
        git -C "$EXPOSE_ROOT" rev-parse HEAD
        git -C "$EXPOSE_ROOT" rev-parse 'HEAD^{tree}'
        git -C "$EXPOSE_ROOT" status --porcelain --untracked-files=all
        git -C "$EXACT_ROOT" rev-parse HEAD
        git -C "$EXACT_ROOT" rev-parse 'HEAD^{tree}'
        git -C "$EXACT_ROOT" status --porcelain --untracked-files=all
    } >"$EVIDENCE_DIR/source-identities.txt"
    {
        sha256sum "$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_boot_assembler.py"
        sha256sum "$EXPOSE_ROOT/tools/noncredit-boot-assembler/$COMPARISON_POLICY_BASENAME"
        sha256sum "$EXPOSE_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh"
        sha256sum "$EXPOSE_ROOT/tools/exact-native-host/Cargo.lock"
    } >"$EVIDENCE_DIR/sources.sha256"
    sources_check
    mark_complete sources "$EVIDENCE_DIR/sources.sha256" "Existing pristine Exact and Expose checkouts verified without fetch"
}

inputs_check() {
    [ -s "$EVIDENCE_DIR/input-pins.sha256" ] || return 1
    [ -s "$EVIDENCE_DIR/acm-151-substitution.txt" ] || return 1
    [ -s "$EVIDENCE_DIR/kernel-source-identity.txt" ] || return 1
    [ -s "$EVIDENCE_DIR/vendor-dlkm-relative.txt" ] || return 1
    [ "$(sha256sum "$GOLDEN_IMAGE" | awk '{print $1}')" = "$GOLDEN_SHA256" ] || return 1
    [ "$(sha256sum "$STOCK_BOOT" | awk '{print $1}')" = "$STOCK_BOOT_SHA256" ] || return 1
    [ "$(sha256sum "$SYSTEM_TRUSTED_KEYS" | awk '{print $1}')" = "$SYSTEM_TRUSTED_KEYS_SHA256" ] || return 1
    [ "$(git -C "$KERNEL_BASE_DIR" rev-parse HEAD)" = "$KERNEL_COMMIT" ] || return 1
    [ -s "$D3_MODULE_LIST" ] || return 1
    plain_local_file "$D3_AUX_INPUTS" || return 1
    sha256sum -c "$EVIDENCE_DIR/input-pins.sha256" >/dev/null
}

inputs_body() {
    [ "$(git -C "$KERNEL_BASE_DIR" rev-parse HEAD)" = "$KERNEL_COMMIT" ] || \
        die "local kernel source is not at the pinned commit"
    [ -z "$(git -C "$KERNEL_BASE_DIR" status --porcelain --untracked-files=all)" ] || \
        die "local kernel source is dirty"
    printf 'kernel_path=%s\nkernel_commit=%s\nkernel_tree=%s\n' \
        "$KERNEL_BASE_DIR" "$KERNEL_COMMIT" \
        "$(git -C "$KERNEL_BASE_DIR" rev-parse 'HEAD^{tree}')" \
        >"$EVIDENCE_DIR/kernel-source-identity.txt"

    [ "$(sha256sum "$GOLDEN_IMAGE" | awk '{print $1}')" = "$GOLDEN_SHA256" ] || \
        die "golden image does not have its byte-verified SHA-256"
    [ "$(sha256sum "$STOCK_BOOT" | awk '{print $1}')" = "$STOCK_BOOT_SHA256" ] || \
        die "stock boot container does not have the reviewed SHA-256"
    [ "$(sha256sum "$SYSTEM_TRUSTED_KEYS" | awk '{print $1}')" = "$SYSTEM_TRUSTED_KEYS_SHA256" ] || \
        die "module-signing certificate does not have the reviewed SHA-256"
    grep -Fq "$CLANG_BUILD_ID" "$KERNEL_CONFIG" || \
        die "acm-151 .config does not report clang build $CLANG_BUILD_ID"
    [ "$(cat "$KERNEL_OUT/include/config/kernel.release")" = \
        "6.6.92-android15-8-g3637f4904cf5-ab13944661-4k+" ] || \
        die "acm-151 kernel.release differs from the golden banner release"

    local vendor_modules_relative="${VENDOR_DLKM_RELATIVE:-vendor_dlkm/lib/modules}"
    case "$vendor_modules_relative" in /*|*..*) die "VENDOR_DLKM_RELATIVE must be a safe relative path" ;; esac
    [ -d "$VENDOR_ARCHIVE/$vendor_modules_relative" ] || \
        die "vendor module directory is absent: $vendor_modules_relative"
    printf '%s\n' "$vendor_modules_relative" >"$EVIDENCE_DIR/vendor-dlkm-relative.txt"

    cat >"$EVIDENCE_DIR/acm-151-substitution.txt" <<EOF
authorization=owner-directed
substitution=acm-151 config and abi_symbollist.raw stand in for unavailable acm-163 review tuple
config_path=$KERNEL_CONFIG
config_sha256=$(sha256sum "$KERNEL_CONFIG" | awk '{print $1}')
abi_symbollist_path=$ABI_SYMLIST
abi_symbollist_sha256=$(sha256sum "$ABI_SYMLIST" | awk '{print $1}')
risk_observer=$COMPARISON_JSON
policy_widening=forbidden
EOF

    {
        sha256sum "$KERNEL_CONFIG"
        sha256sum "$ABI_SYMLIST"
        sha256sum "$STOCK_BOOT"
        sha256sum "$GOLDEN_IMAGE"
        sha256sum "$SYSTEM_TRUSTED_KEYS"
        sha256sum "$D3_MODULE_LIST"
        sha256sum "$D3_AUX_INPUTS"
        sha256sum "$EVIDENCE_DIR/acm-151-substitution.txt"
        sha256sum "$EVIDENCE_DIR/kernel-source-identity.txt"
    } >"$EVIDENCE_DIR/input-pins.sha256"
    inputs_check
    mark_complete inputs "$EVIDENCE_DIR/input-pins.sha256" "Provisioned local inputs and reviewed D3 files hash-bound without SSH or copying"
}

leaf_check() {
    [ -s "$LEAF_ROOT/leaf-artifacts.sha256" ] || return 1
    [ -s "$ARTIFACT_DIR/expose-tool" ] || return 1
    [ -s "$ARTIFACT_DIR/expose-init-runtime" ] || return 1
    [ -s "$ARTIFACT_DIR/expose-init" ] || return 1
    [ -s "$ARTIFACT_DIR/expose-drm-probe" ] || return 1
    [ -s "$ARTIFACT_DIR/expose-exact-native-host-gate" ] || return 1
    (cd / && sha256sum -c "$LEAF_ROOT/leaf-artifacts.sha256") >/dev/null
}

validate_compiler_define() {
    local argument="$1"
    local definition="${argument#-D}"
    local name="${definition%%=*}"
    local value="${definition#*=}"

    [ "$definition" != "$name" ] || die "compiler define has no value: $argument"
    case "$definition" in
        *$'\n'*|*$'\r'*|*$'\t'*) die "compiler define contains trace or control characters: $name" ;;
    esac
    [[ "$name" =~ ^[A-Z][A-Z0-9_]*$ ]] || die "compiler define has an invalid name: $name"
    case "$name" in
        EXPOSE_ENABLE_*|EXPOSE_NONCREDIT_MODULE_SIG_PROTECT)
            [[ "$value" =~ ^[01]$ ]] || die "$name must be exactly 0 or 1"
            ;;
        EXPOSE_STAGE0_*_SECONDS)
            [[ "$value" =~ ^(0|[1-9][0-9]*)$ ]] || die "$name must be a decimal integer"
            ;;
        EXPOSE_NONCREDIT_MODULE_COUNT|EXPOSE_NONCREDIT_MODULE_LOAD_PASSES)
            [[ "$value" =~ ^[1-9][0-9]*$ ]] && [ "$value" -le 4096 ] || \
                die "$name must be a decimal integer from 1 through 4096"
            ;;
        EXPOSE_NONCREDIT_MODULE_LIST_SHA256)
            [[ "$value" =~ ^\"[0-9a-f]{64}\"$ ]] || die "$name must be a quoted lowercase SHA-256"
            ;;
        EXPOSE_INIT_TAG|EXPOSE_NONCREDIT_ARTIFACT_NAME|EXPOSE_NONCREDIT_MODULE_ARCHIVE_BUILD|\
        EXPOSE_NONCREDIT_INSTALLED_BUILD|EXPOSE_NONCREDIT_BUILD_RELATION)
            [[ "$value" =~ ^\"[A-Za-z0-9._:+/-]+\"$ ]] || die "$name must be a quoted single-line token"
            ;;
        *)
            die "compiler define has no declared validation rule: $name"
            ;;
    esac
}

run_compiler() {
    local compiler="$1"
    shift
    local argument
    for argument in "$@"; do
        case "$argument" in
            -D*) validate_compiler_define "$argument" ;;
        esac
    done
    "$compiler" "$@"
}

verify_vendor_module() {
    local name="$1" bytes="$2" expected="$3"
    local path="$MODULE_DIR/$name"
    [ "$(stat -c '%s' "$path")" = "$bytes" ] || die "wrong byte size for $name"
    [ "$(sha256sum "$path" | awk '{print $1}')" = "$expected" ] || die "wrong SHA-256 for $name"
}

leaf_body() {
    archive_partial "$LEAF_ROOT" leaf
    mkdir -p "$ARTIFACT_DIR" "$MODULE_DIR" \
        "$D3_MATERIALIZED_DIR" "$LEAF_ROOT/sgm-module"
    [ -z "$(git -C "$EXPOSE_ROOT" status --porcelain --untracked-files=all)" ] || die "Expose root is dirty"
    [ -z "$(git -C "$EXACT_ROOT" status --porcelain --untracked-files=all)" ] || die "Exact root is dirty"
    [ "$(git -C "$EXPOSE_ROOT" rev-parse HEAD)" = "$EXPOSE_COMMIT" ]
    [ "$(git -C "$EXACT_ROOT" rev-parse HEAD)" = "$EXACT_COMMIT" ]
    git -C "$EXPOSE_ROOT" rev-parse HEAD >"$LEAF_ROOT/expose.commit"
    git -C "$EXACT_ROOT" rev-parse HEAD >"$LEAF_ROOT/exact.commit"
    [ "$(sha256sum "$PREBUILT_EXACT_HOST_GATE" | awk '{print $1}')" = \
        "$EXACT_HOST_GATE_SHA256" ] || die "prebuilt Exact host gate hash differs"
    [ "$(sha256sum "$PREBUILT_DRM_PROBE" | awk '{print $1}')" = \
        "$DRM_PROBE_SHA256" ] || die "prebuilt DRM probe hash differs"
    install -m 0755 "$PREBUILT_EXACT_HOST_GATE" \
        "$ARTIFACT_DIR/expose-exact-native-host-gate"
    install -m 0755 "$PREBUILT_DRM_PROBE" "$ARTIFACT_DIR/expose-drm-probe"
    {
        printf 'source=%s\nsha256=%s\n' "$PREBUILT_EXACT_HOST_GATE" \
            "$EXACT_HOST_GATE_SHA256"
        printf 'source=%s\nsha256=%s\n' "$PREBUILT_DRM_PROBE" \
            "$DRM_PROBE_SHA256"
        printf 'build_link_flags=-C link-self-contained=no\n'
        printf 'cc_rs_compiler=%s\n' "$MUSL_CC"
    } >"$EVIDENCE_DIR/prebuilt-rust-leaves.txt"

    run_compiler aarch64-linux-gnu-gcc -static -Os -s -Wall -Wextra \
        -DEXPOSE_ENABLE_PMSG_EVIDENCE=1 -o "$ARTIFACT_DIR/expose-tool" \
        "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/payload/expose-tool.c"
    run_compiler aarch64-linux-gnu-gcc -static -Os -s -Wall -Wextra \
        "-DEXPOSE_INIT_TAG=\"$PROBE_TAG\"" \
        -DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1 \
        -DEXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER=1 \
        -DEXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE=1 \
        -DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1 \
        -DEXPOSE_ENABLE_STAGE0_EXPLICIT_DEV=1 \
        -DEXPOSE_ENABLE_STAGE0_STORAGE_PROBE=1 \
        -DEXPOSE_ENABLE_STAGE0_CONTROL_PLANE=1 \
        -DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1 \
        -DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1 \
        -DEXPOSE_ENABLE_STAGE0_PAYLOAD=1 \
        -DEXPOSE_STAGE0_DWELL_SECONDS=10 \
        -DEXPOSE_STAGE0_CONTROL_SECONDS=420 \
        -DEXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS=0 \
        -o "$ARTIFACT_DIR/expose-init-runtime" \
        "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/expose-init.c"

    install -m 0644 "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/Makefile" \
        "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose_sgm_force_regulators.c" \
        "$LEAF_ROOT/sgm-module/"
    mkdir -p "$LEAF_KERNEL_OUT"
    cp -a --reflink=auto "$KERNEL_OUT/." "$LEAF_KERNEL_OUT/"
    make -C "$KERNEL_BASE_DIR" O="$LEAF_KERNEL_OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 \
        PATH="$CLANG_DIR/bin:$PATH" M="$LEAF_ROOT/sgm-module" modules
    install -m 0644 "$LEAF_ROOT/sgm-module/expose_sgm_force_regulators.ko" \
        "$MODULE_DIR/expose_sgm_force_regulators.ko"

    install -m 0444 "$D3_MODULE_LIST" "$ARTIFACT_DIR/expose-modules.load"
    python3 "$EXPOSE_ROOT/tools/expose_module_load_list.py" \
        "$ARTIFACT_DIR/expose-modules.load"
    local filename module_name arguments source_module
    while IFS=$'\t' read -r filename module_name arguments; do
        case "$filename" in
            expose_sgm_force_regulators.ko) source_module="$MODULE_DIR/expose_sgm_force_regulators.ko" ;;
            *) source_module="$D3_MODULE_DIR/$filename" ;;
        esac
        [ -f "$source_module" ] && [ ! -L "$source_module" ] || die "D3 module input is missing or a symlink: $filename"
        install -m 0444 "$source_module" "$D3_MATERIALIZED_DIR/$filename"
    done <"$ARTIFACT_DIR/expose-modules.load"
    local d3_count d3_sha module_sig_protect_int vendor_relative vendor_modules
    d3_count="$(wc -l <"$ARTIFACT_DIR/expose-modules.load" | tr -d ' ')"
    d3_sha="$(sha256sum "$ARTIFACT_DIR/expose-modules.load" | awk '{print $1}')"
    [ "$d3_count" -ge 1 ] && [ "$d3_count" -le 4096 ]
    [ "$(find "$D3_MATERIALIZED_DIR" -maxdepth 1 -type f -name '*.ko' | wc -l | tr -d ' ')" = "$d3_count" ]
    sha256sum "$D3_MODULE_LIST" "$D3_AUX_INPUTS" >"$LEAF_ROOT/reviewed-input-plans.sha256"

    case "${MODULE_SIG_PROTECT:-true}" in
        true) module_sig_protect_int=1 ;;
        false) module_sig_protect_int=0 ;;
        *) die "MODULE_SIG_PROTECT must be true or false" ;;
    esac
    run_compiler aarch64-linux-gnu-gcc -static -Os -s -Wall -Wextra \
        "-DEXPOSE_NONCREDIT_ARTIFACT_NAME=\"$ARTIFACT_NAME\"" \
        '-DEXPOSE_NONCREDIT_MODULE_ARCHIVE_BUILD="2603231635"' \
        '-DEXPOSE_NONCREDIT_INSTALLED_BUILD="2601281407"' \
        '-DEXPOSE_NONCREDIT_BUILD_RELATION="mismatch-acknowledged"' \
        "-DEXPOSE_NONCREDIT_MODULE_LIST_SHA256=\"$d3_sha\"" \
        "-DEXPOSE_NONCREDIT_MODULE_COUNT=$d3_count" \
        "-DEXPOSE_NONCREDIT_MODULE_SIG_PROTECT=$module_sig_protect_int" \
        -DEXPOSE_NONCREDIT_MODULE_LOAD_PASSES=4 \
        -o "$ARTIFACT_DIR/expose-init" \
        "$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_init.c"

    vendor_relative="$(cat "$EVIDENCE_DIR/vendor-dlkm-relative.txt")"
    vendor_modules="$VENDOR_ARCHIVE/$vendor_relative"
    python3 "$EXPOSE_ROOT/tools/focaltech_touch_loader.py" \
        --source "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/payload/expose-tool.c" \
        --load-order "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load" \
        >"$EVIDENCE_DIR/focaltech-touch-loader-order.txt"
    while IFS= read -r filename; do
        [ -n "$filename" ] || die "blank touch-module list row"
        [ -f "$vendor_modules/$filename" ] || die "vendor archive lacks $filename"
        install -m 0644 "$vendor_modules/$filename" "$MODULE_DIR/$filename"
    done <"$EVIDENCE_DIR/focaltech-touch-loader-order.txt"
    install -m 0644 \
        "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung1-n-silver-exact-touch-target.rc" \
        "$ARTIFACT_DIR/expose-rc"
    install -m 0644 \
        "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load" \
        "$ARTIFACT_DIR/expose-focaltech-touch-modules.load"

    verify_vendor_module touchpanel_event_notify.ko 12608 ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe
    verify_vendor_module spi-msm-geni.ko 119192 d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd
    verify_vendor_module ft3683g.ko 502384 182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600

    file "$ARTIFACT_DIR/expose-tool" "$ARTIFACT_DIR/expose-init" \
        "$ARTIFACT_DIR/expose-init-runtime" "$ARTIFACT_DIR/expose-drm-probe" \
        "$ARTIFACT_DIR/expose-exact-native-host-gate" >"$ARTIFACT_DIR/file.txt"
    readelf -l "$ARTIFACT_DIR/expose-drm-probe" >"$ARTIFACT_DIR/expose-drm-probe.readelf.txt"
    readelf -l "$ARTIFACT_DIR/expose-exact-native-host-gate" >"$ARTIFACT_DIR/expose-exact-native-host-gate.readelf.txt"
    if grep -q 'Requesting program interpreter' "$ARTIFACT_DIR/expose-drm-probe.readelf.txt"; then
        die "expose-drm-probe is dynamically linked"
    fi
    if grep -q 'Requesting program interpreter' "$ARTIFACT_DIR/expose-exact-native-host-gate.readelf.txt"; then
        die "expose-exact-native-host-gate is dynamically linked"
    fi

    find "$ARTIFACT_DIR" "$MODULE_DIR" "$D3_MATERIALIZED_DIR" -type f -print0 | \
        sort -z | xargs -0 sha256sum >"$LEAF_ROOT/leaf-artifacts.sha256"
    leaf_check
    [ -z "$(git -C "$EXPOSE_ROOT" status --porcelain --untracked-files=all)" ]
    [ -z "$(git -C "$EXACT_ROOT" status --porcelain --untracked-files=all)" ]
    mark_complete leaf "$LEAF_ROOT/leaf-artifacts.sha256" "Manifest leaf artifacts built and hash-verified"
}

assembly_check() {
    local assembler="$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_boot_assembler.py"
    [ -s "$CANDIDATE_IMAGE" ] || return 1
    [ -s "$RUN_ROOT/candidate-image.sha256" ] || return 1
    [ -s "$DECLARED_MANIFEST" ] || return 1
    [ -s "$INPUT_PLAN" ] || return 1
    (cd / && sha256sum -c "$RUN_ROOT/candidate-image.sha256") >/dev/null
    python3 "$assembler" "$ASSEMBLER_VALIDATE_COMMAND" \
        --manifest "$DECLARED_MANIFEST" >/dev/null
    python3 "$assembler" inspect --image "$CANDIDATE_IMAGE" | python3 -c '
import json
import sys

inspection = json.load(sys.stdin)
offending = [
    {"gid": row["gid"], "path": row["path"], "uid": row["uid"]}
    for row in inspection["initramfs"]["entries"]
    if row["uid"] != 0 or row["gid"] != 0
]
if offending:
    print(
        "ERROR: assembled built-in initramfs contains non-root-owned entries: "
        + json.dumps({"offending_entries": offending}, sort_keys=True, separators=(",", ":")),
        file=sys.stderr,
    )
    raise SystemExit(1)
entries = {row["path"]: row for row in inspection["initramfs"]["entries"]}
expected_mount_directories = {
    path: {
        "gid": 0,
        "kind": "directory",
        "mode": "0755",
        "nlink": 2,
        "path": path,
        "size": 0,
        "uid": 0,
    }
    for path in ("/dev", "/proc", "/sys")
}
mount_mismatches = {
    path: {"actual": entries.get(path, "<absent>"), "expected": expected}
    for path, expected in expected_mount_directories.items()
    if entries.get(path) != expected
}
if mount_mismatches:
    print(
        "ERROR: assembled built-in initramfs lacks exact boot mount directories: "
        + json.dumps(
            {"mount_directory_mismatches": mount_mismatches},
            sort_keys=True,
            separators=(",", ":"),
        ),
        file=sys.stderr,
    )
    raise SystemExit(1)
'
}

generate_declared_manifest() {
    local assembler="$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_boot_assembler.py"
    local kernel_archive_sha make_jobs
    kernel_archive_sha="$(python3 "$assembler" hash-git-archive "$KERNEL_BASE_DIR" "$KERNEL_COMMIT")"
    make_jobs="${MAKE_JOBS:-$(nproc)}"
    [[ "$make_jobs" =~ ^[1-9][0-9]*$ ]] && [ "$make_jobs" -le 512 ] || die "MAKE_JOBS must be 1..512"
    export EXPOSE_ROOT EXACT_ROOT KERNEL_BASE_DIR KERNEL_CONFIG ABI_SYMLIST
    export CLANG_DIR SYSTEM_TRUSTED_KEYS STOCK_BOOT D3_AUX_INPUTS
    export KERNEL_COMMIT KERNEL_ARCHIVE_SHA256="$kernel_archive_sha"
    export CLANG_BINARY="$CLANG_DIR/bin/clang"
    export BUILDER_SCRIPT="$EXPOSE_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh"
    export NONCREDIT_BUILD_ROOT="${NONCREDIT_BUILD_ROOT:-/home/ccheever/expose-build}"
    mkdir -p "$NONCREDIT_BUILD_ROOT"
    export MAKE_JOBS="$make_jobs"
    export MODULE_SIG_PROTECT="${MODULE_SIG_PROTECT:-true}"
    export KBUILD_BUILD_TIMESTAMP="${KBUILD_BUILD_TIMESTAMP:-Sat Aug 16 00:04:49 UTC 2025}"
    export DECLARED_MANIFEST INPUT_PLAN ARTIFACT_NAME PROBE_TAG IMAGE_CLASS
    export BUILD_GATELESS_NONCREDIT_INIT_DIAGNOSTIC_ONLY

    python3 - "$DECLARED_MANIFEST" "$INPUT_PLAN" "$ARTIFACT_DIR" "$MODULE_DIR" "$D3_MATERIALIZED_DIR" <<'PY'
import hashlib
import json
import os
import sys
from pathlib import Path

manifest_path, plan_path, artifact_text, module_text, d3_text = map(Path, sys.argv[1:])
root = Path(os.environ["EXPOSE_ROOT"]).resolve(strict=True)
sys.path.insert(0, str(root / "tools"))
from expose_module_load_list import parse_module_load_list
from focaltech_touch_loader import (
    verify_loader_and_load_order,
    verify_staged_touch_modules,
)

def plain(value):
    path = Path(value)
    if not path.is_absolute() or path != path.resolve(strict=True):
        raise SystemExit(f"not a canonical absolute input: {path}")
    status = path.lstat()
    if path.is_symlink() or not path.is_file():
        raise SystemExit(f"not a plain input file: {path}")
    data = path.read_bytes()
    if len(data) != status.st_size:
        raise SystemExit(f"input changed while reading: {path}")
    return path, data

def row(source, destination, mode):
    path, data = plain(source)
    if destination.endswith(".ko") or destination.startswith("/lib/firmware/"):
        try:
            path.relative_to(root)
        except ValueError:
            pass
        else:
            raise SystemExit(f"vendor byte points into tracked tree: {path}")
    return {"source": {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}, "destination": destination, "mode": mode}

def directory(destination):
    return {"kind": "directory", "destination": destination, "mode": "0755", "uid": 0, "gid": 0}

rows = [
    directory("/dev"),
    directory("/proc"),
    directory("/sys"),
    row(artifact_text / "expose-tool", "/expose-tool", "0755"),
    row(artifact_text / "expose-rc", "/expose-rc", "0644"),
    row(artifact_text / "expose-drm-probe", "/expose-drm-probe", "0755"),
    row(artifact_text / "expose-exact-native-host-gate", "/expose-exact-native-host-gate", "0755"),
    row(artifact_text / "expose-modules.load", "/expose-modules.load", "0444"),
    row(artifact_text / "expose-focaltech-touch-modules.load", "/expose-focaltech-touch-modules.load", "0444"),
    row(module_text / "expose_sgm_force_regulators.ko", "/expose-extra-modules/expose_sgm_force_regulators.ko", "0444"),
]
if os.environ["BUILD_GATELESS_NONCREDIT_INIT_DIAGNOSTIC_ONLY"] == "1":
    rows.append(row(artifact_text / "expose-init-runtime", "/expose-init", "0755"))
else:
    rows.extend([
        row(artifact_text / "expose-init", "/expose-init", "0755"),
        row(artifact_text / "expose-init-runtime", "/expose-init-runtime", "0755"),
    ])
touch_modules = verify_loader_and_load_order(
    root / "src/phase0/nothing-builtin-init/payload/expose-tool.c",
    artifact_text / "expose-focaltech-touch-modules.load",
)
verify_staged_touch_modules(
    module_text,
    touch_modules,
    ignored=frozenset({"expose_sgm_force_regulators.ko"}),
)
for name in touch_modules:
    rows.append(row(module_text / name, "/expose-extra-modules/" + name, "0444"))

load_entries = parse_module_load_list(artifact_text / "expose-modules.load")
for entry in load_entries:
    rows.append(row(d3_text / entry.filename, "/lib/modules/" + entry.filename, "0444"))

for number, line in enumerate(Path(os.environ["D3_AUX_INPUTS"]).read_text(encoding="utf-8").splitlines(), 1):
    if not line:
        raise SystemExit(f"blank D3 auxiliary row at line {number}")
    fields = line.split("\t")
    if len(fields) != 3:
        raise SystemExit(f"malformed D3 auxiliary row at line {number}")
    rows.append(row(*fields))

destinations = [entry["destination"] for entry in rows]
if len(destinations) != len(set(destinations)):
    raise SystemExit("duplicate initramfs destination")
with plan_path.open("x", encoding="utf-8") as output:
    for entry in sorted(rows, key=lambda item: item["destination"]):
        if entry.get("kind") == "directory":
            output.write(
                f'directory\t{entry["destination"]}\t{entry["mode"]}\t'
                f'{entry["uid"]}\t{entry["gid"]}\n'
            )
        else:
            source = entry["source"]
            output.write(
                f'file\t{source["path"]}\t{entry["destination"]}\t{entry["mode"]}\t'
                f'{source["size"]}\t{source["sha256"]}\n'
            )

def pin(name):
    path, data = plain(os.environ[name])
    return {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}

sig_protect = os.environ["MODULE_SIG_PROTECT"]
if sig_protect not in ("true", "false"):
    raise SystemExit("MODULE_SIG_PROTECT must be true or false")
manifest = {
    "schema_version": 1,
    "artifact": {"name": os.environ["ARTIFACT_NAME"], "probe_tag": os.environ["PROBE_TAG"]},
    "claims": {"image_class": os.environ["IMAGE_CLASS"], "llp_0137_item_12_qualified": False, "llp_0147_developer_pixel_proof": False, "llp_0151_credit": False},
    "build_identities": {"module_archive_build": "2603231635", "installed_build": "2601281407", "relation": "mismatch-acknowledged"},
    "kernel": {
        "source_dir": str(Path(os.environ["KERNEL_BASE_DIR"]).resolve(strict=True)),
        "commit": os.environ["KERNEL_COMMIT"], "archive_sha256": os.environ["KERNEL_ARCHIVE_SHA256"],
        "config": pin("KERNEL_CONFIG"), "abi_symbollist": pin("ABI_SYMLIST"),
        "clang_dir": str(Path(os.environ["CLANG_DIR"]).resolve(strict=True)), "clang": pin("CLANG_BINARY"),
        "system_trusted_keys": pin("SYSTEM_TRUSTED_KEYS"), "build_user": "kleaf",
        "build_host": "expose-rung1-noncredit", "build_timestamp": os.environ["KBUILD_BUILD_TIMESTAMP"],
        "module_sig_protect": sig_protect == "true",
    },
    "stock_boot": pin("STOCK_BOOT"),
    "builder": {"driver": "nothing-source-kernel-v1", "script": pin("BUILDER_SCRIPT"), "expose_build_root": str(Path(os.environ["NONCREDIT_BUILD_ROOT"]).resolve(strict=True)), "make_jobs": int(os.environ["MAKE_JOBS"])},
    "initramfs": {"entries": sorted(rows, key=lambda item: item["destination"])},
    "boot": {"header_version": 4, "ramdisk_size": 0, "cmdline": [
        "rdinit=/expose-init", "init=/expose-init", f'expose.probe={os.environ["PROBE_TAG"]}', "panic=30",
        "ramoops.mem_address=0xaffbff000", "ramoops.mem_size=0x400000", "ramoops.record_size=0",
        "ramoops.console_size=0x200000", "ramoops.pmsg_size=0x200000", "ramoops.ftrace_size=0", "ramoops.mem_type=2",
    ]},
    "module_loading": {"force_load": False, "list_path": "/expose-modules.load", "module_root": "/lib/modules", "ordered_count": len(load_entries)},
}
with manifest_path.open("x", encoding="utf-8") as output:
    json.dump(manifest, output, sort_keys=True, indent=2)
    output.write("\n")
PY
}

assembly_body() {
    [ -f "$GOLDEN_IMAGE" ] && [ -f "$D3_AUX_INPUTS" ] && [ -x "$CLANG_DIR/bin/clang" ]
    archive_partial "$DECLARED_MANIFEST" declared-manifest
    archive_partial "$INPUT_PLAN" input-plan
    archive_partial "$OUTPUT_DIR" assembly-output
    generate_declared_manifest
    local assembler="$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_boot_assembler.py"
    python3 "$assembler" "$ASSEMBLER_VALIDATE_COMMAND" --manifest "$DECLARED_MANIFEST"
    local attempt
    attempt="$RUN_ROOT/noncredit-image-output.attempt-$(date -u +%Y%m%dT%H%M%SZ)-$$"
    local assembly_rc archived_attempt
    if python3 "$assembler" "$ASSEMBLER_ASSEMBLE_COMMAND" \
        --manifest "$DECLARED_MANIFEST" --output-dir "$attempt"; then
        assembly_rc=0
    else
        assembly_rc=$?
        if [ -e "$attempt" ]; then
            archived_attempt="$ATTEMPT_ROOT/assembly-output-$(date -u +%Y%m%dT%H%M%SZ)-$$"
            log "preserving rejected assembly path=$attempt as=$archived_attempt"
            mv "$attempt" "$archived_attempt"
            FAILURE_DETAIL="assembler rejected image; artifacts preserved at $archived_attempt"
        else
            FAILURE_DETAIL="assembler failed before creating an attempt directory"
        fi
        return "$assembly_rc"
    fi
    local attempt_candidate="$attempt/$OUTPUT_FILENAME"
    [ -s "$attempt_candidate" ] || die "assembler did not emit a non-empty candidate image"
    mv "$attempt" "$OUTPUT_DIR"
    sha256sum "$CANDIDATE_IMAGE" >"$RUN_ROOT/candidate-image.sha256"
    assembly_check
    mark_complete assembly "$RUN_ROOT/candidate-image.sha256" "Full source-kernel image assembled under fail-closed noncredit contract"
}

comparison_check() {
    [ -s "$COMPARISON_JSON" ] || return 1
    [ -s "$RUN_ROOT/acm-163-structural.json" ] || return 1
    [ -s "$RUN_ROOT/candidate-structural-readback.json" ] || return 1
    [ -s "$EVIDENCE_DIR/comparison-outcome.txt" ] || return 1
    [ -s "$EVIDENCE_DIR/comparison-outputs.sha256" ] || return 1
    sha256sum -c "$EVIDENCE_DIR/comparison-outputs.sha256" >/dev/null || return 1
    python3 - "$COMPARISON_JSON" "$CANDIDATE_IMAGE" "$GOLDEN_IMAGE" \
        "$EVIDENCE_DIR/comparison-outcome.txt" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

report_path, candidate_path, golden_path, outcome_path = map(Path, sys.argv[1:])
report = json.loads(report_path.read_text(encoding="utf-8"))
outcome = outcome_path.read_text(encoding="utf-8").strip()

def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

if report.get("schema_version") != 1:
    raise SystemExit("comparison report has the wrong schema")
if not isinstance(report.get("equivalent"), bool):
    raise SystemExit("comparison report lacks a boolean equivalent result")
for key in ("explained_differences", "unexplained_differences", "unused_explanations"):
    if not isinstance(report.get(key), list):
        raise SystemExit(f"comparison report lacks {key}")
if not report.get("definition", {}).get("compared"):
    raise SystemExit("comparison report lacks its comparison definition")
candidate = report.get("candidate", {})
golden = report.get("golden", {})
if Path(candidate.get("path", "")).resolve() != candidate_path.resolve():
    raise SystemExit("comparison report names the wrong candidate")
if candidate.get("sha256") != sha256(candidate_path):
    raise SystemExit("comparison report did not hash the candidate image")
if Path(golden.get("path", "")).resolve() != golden_path.resolve():
    raise SystemExit("comparison report names the wrong golden image")
if golden.get("sha256") != sha256(golden_path):
    raise SystemExit("comparison report did not hash the golden image")
expected_outcome = "passed" if report["equivalent"] else "failed-with-report"
if outcome != expected_outcome:
    raise SystemExit("comparison outcome disagrees with the comparison report")
PY
}

comparison_body() {
    local assembler="$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_boot_assembler.py"
    local policy="$EXPOSE_ROOT/tools/noncredit-boot-assembler/$COMPARISON_POLICY_BASENAME"
    archive_partial "$RUN_ROOT/acm-163-structural.json" golden-inspection
    archive_partial "$RUN_ROOT/candidate-structural-readback.json" candidate-inspection
    archive_partial "$COMPARISON_JSON" comparison
    python3 "$assembler" inspect --image "$GOLDEN_IMAGE" --output "$RUN_ROOT/acm-163-structural.json"
    python3 "$assembler" inspect --image "$CANDIDATE_IMAGE" --output "$RUN_ROOT/candidate-structural-readback.json"
    local comparison_rc
    # Named exception: comparator rc=1 means it produced a valid policy-mismatch
    # report. The report is preserved, and the overall runner still exits nonzero.
    if python3 "$assembler" compare --golden "$GOLDEN_IMAGE" --candidate "$CANDIDATE_IMAGE" \
        --policy "$policy" --output "$COMPARISON_JSON"; then
        comparison_rc=0
    else
        comparison_rc=$?
    fi
    case "$comparison_rc" in
        0) printf 'passed\n' >"$EVIDENCE_DIR/comparison-outcome.txt" ;;
        1) printf 'failed-with-report\n' >"$EVIDENCE_DIR/comparison-outcome.txt" ;;
        *) die "structural comparator failed without a policy result (rc=$comparison_rc)" ;;
    esac
    {
        sha256sum "$RUN_ROOT/acm-163-structural.json"
        sha256sum "$RUN_ROOT/candidate-structural-readback.json"
        sha256sum "$COMPARISON_JSON"
        sha256sum "$policy"
    } >"$EVIDENCE_DIR/comparison-outputs.sha256"
    comparison_check
    mark_complete comparison "$EVIDENCE_DIR/comparison-outputs.sha256" \
        "Comparator completed; policy result=$(cat "$EVIDENCE_DIR/comparison-outcome.txt")"
}

summary_check() {
    [ -s "$REPORT_FILE" ] && [ -s "$EVIDENCE_DIR/summary.txt" ]
}

summary_body() {
    printf 'report=%s\ncompleted_at_utc=%s\n' "$REPORT_FILE" "$(utc_now)" >"$EVIDENCE_DIR/summary.txt"
    generate_report
    mark_complete summary "$EVIDENCE_DIR/summary.txt" "Single JSON report written"
}

final_deliverables_valid() {
    assembly_check && comparison_check && summary_check
}

prepare_run_state() {
    local stage marker recorded_version
    for stage in preflight toolchains sources inputs leaf assembly comparison summary complete; do
        marker="$STAGE_DIR/$stage.complete"
        if [ -e "$marker" ]; then
            recorded_version=""
            if ! read -r recorded_version _ <"$marker"; then
                recorded_version=""
            fi
            if [ "$recorded_version" != "$SCRIPT_VERSION" ]; then
                archive_partial "$marker" "$stage-obsolete-completion-marker"
            fi
        fi
        write_status "$stage" "not-started" "awaiting this run" 0
    done
}

self_test_missing_input_body() {
    local traced_count
    traced_count="$(printf '17\n')"
    [ "$traced_count" = "17" ] || die "xtrace contaminated a compiler-define command substitution"
    validate_compiler_define "-DEXPOSE_NONCREDIT_MODULE_COUNT=$traced_count"
    validate_compiler_define '-DEXPOSE_NONCREDIT_MODULE_LIST_SHA256="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"'
    validate_compiler_define '-DEXPOSE_NONCREDIT_ARTIFACT_NAME="self-test"'
    [ -s "$D3_MODULE_LIST" ] || die "declared input is missing or empty: $D3_MODULE_LIST"
}

prepare_run_state

if [ "$SELF_TEST_CHILD" = "1" ]; then
    run_stage preflight preflight_check self_test_missing_input_body
    die "self-test unexpectedly accepted a deliberately missing declared input"
fi

run_stage preflight preflight_check preflight_body
run_stage toolchains toolchains_check toolchains_body
run_stage sources sources_check sources_body
run_stage inputs inputs_check inputs_body
run_stage leaf leaf_check leaf_body
run_stage assembly assembly_check assembly_body
run_stage comparison comparison_check comparison_body
run_stage summary summary_check summary_body

CURRENT_STAGE="complete"
if [ "$(cat "$EVIDENCE_DIR/comparison-outcome.txt")" = "failed-with-report" ]; then
    FINAL_EXIT=1
    write_status complete "comparison-failed-with-report" \
        "Nightly deliverable is intact; unexplained or stale-policy differences require review" 1
    generate_report
    log "comparison failed as anticipated; preserving report and exiting nonzero"
    ERROR_REPORTED=1
    exit 1
fi

write_status complete "complete" "all stages and structural comparison passed" 0
generate_report
log "all stages passed"
