#!/usr/bin/env bash
# Build the N-SILVER rung-1 noncredit diagnostic image on the Linux build machine.
#
# This script is deliberately host-only. It creates command guards for Android
# device tools and host module loaders before any build stage begins.
#
# @ref LLP 0118#artifact-provenance-rules — Vendor inputs stay external and hash-bound.
# @ref LLP 0126#linux-build-machine — This host has multiple phones; device tools stay guarded.
# @ref LLP 0137#stock-kmi-kernel-module-contract — This stays noncredit, not qualification.

set -Eeuo pipefail
umask 022

readonly SCRIPT_VERSION="nothing-rung1-unattended-v2"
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

usage() {
    cat <<'EOF'
Usage:
  tools/run-nothing-rung1-unattended-build.sh

This script has no interactive mode and accepts no positional arguments.
Required environment variables:
  EXPOSE_COMMIT=<exact 40-hex commit in the pristine local Expose root>
  D3_MODULE_LIST=<absolute reviewed three-field module-load TSV>
  D3_MODULE_DIR=<absolute reviewed flat module-closure directory>
  D3_AUX_INPUTS=<absolute reviewed three-field auxiliary-input TSV>

It must run as user ccheever on the Minisforum Linux build machine
(ccheever-minisforum-ai-series). It performs no SSH or device action.
EOF
}

case "${1:-}" in
    -h|--help)
        usage
        exit 0
        ;;
    '') ;;
    *)
        usage >&2
        exit 2
        ;;
esac

WORK_ROOT="${RUNG1_WORK_ROOT:-/home/ccheever/n-silver-rung1/unattended-build}"
case "$WORK_ROOT" in
    /home/ccheever/*) ;;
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
readonly CANDIDATE_IMAGE="$OUTPUT_DIR/n-silver-rung1-exact-touch-v1-noncredit-diagnostic.noncredit-diagnostic.boot.img"
readonly COMPARISON_JSON="$RUN_ROOT/acm-163-structural-comparison.json"

mkdir -p "$LOG_DIR" "$STAGE_DIR" "$EVIDENCE_DIR" "$ATTEMPT_ROOT"

exec 9>"$WORK_ROOT/run.lock"
if ! flock -n 9; then
    echo "ERROR: another rung-1 unattended run holds $WORK_ROOT/run.lock" >&2
    exit 3
fi

exec > >(tee -a "$LOG_FILE") 2>&1
export BASH_XTRACEFD=1
export PS4='+ utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) rc=$? ${BASH_SOURCE##*/}:${LINENO}: '

CURRENT_STAGE="bootstrap"
FINAL_EXIT=0
ERROR_REPORTED=0

utc_now() {
    date -u +%Y-%m-%dT%H:%M:%SZ
}

log() {
    printf '%s stage=%s %s\n' "$(utc_now)" "$CURRENT_STAGE" "$*"
}

die() {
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
    sync "$target" || true
}

mark_complete() {
    local stage="$1"
    local evidence="$2"
    local detail="${3:-complete}"
    local marker="$STAGE_DIR/$stage.complete"
    local evidence_sha
    evidence_sha="$(sha256sum "$evidence" | awk '{print $1}')"
    printf '%s  %s\n' "$evidence_sha" "$evidence" >"$marker.tmp.$$"
    mv "$marker.tmp.$$" "$marker"
    write_status "$stage" "complete" "$detail" 0
}

completion_evidence_valid() {
    local stage="$1"
    local marker="$STAGE_DIR/$stage.complete"
    local expected path actual
    [ -f "$marker" ] || return 1
    read -r expected path <"$marker" || return 1
    [ -f "$path" ] || return 1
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
    set +e
    mkdir -p "$RUN_ROOT"
    REPORT_FILE="$REPORT_FILE" RUN_ROOT="$RUN_ROOT" STAGE_DIR="$STAGE_DIR" \
        EVIDENCE_DIR="$EVIDENCE_DIR" LOG_FILE="$LOG_FILE" \
        SCRIPT_VERSION="$SCRIPT_VERSION" CURRENT_STAGE="$CURRENT_STAGE" \
        FINAL_EXIT="$FINAL_EXIT" python3 - <<'PY'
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
    sync "$REPORT_FILE" || true
}

on_error() {
    local rc="$1"
    local line="$2"
    local command="$3"
    set +e
    if [ "$ERROR_REPORTED" -eq 1 ]; then
        return 0
    fi
    FINAL_EXIT="$rc"
    ERROR_REPORTED=1
    log "FAILED rc=$rc line=$line command=$command"
    write_status "$CURRENT_STAGE" "failed" "line=$line command=$command" "$rc"
    generate_report
}

on_exit() {
    local rc="$1"
    set +e
    if [ "$FINAL_EXIT" -eq 0 ]; then
        FINAL_EXIT="$rc"
    fi
    if [ "$rc" -ne 0 ] && [ "$ERROR_REPORTED" -eq 0 ]; then
        write_status "$CURRENT_STAGE" "failed" "process exited without an ERR trap" "$rc"
    fi
    generate_report
    log "EXIT rc=$rc report=$REPORT_FILE log=$LOG_FILE"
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
        die "completion marker exists but recorded outputs no longer validate"
    fi
    write_status "$stage" "running" "stage started" 0
    "$body_function"
    log "END success"
}

preflight_check() {
    [ -f "$EVIDENCE_DIR/preflight.txt" ]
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

    for name in awk bash basename cmp cp cpio cut df file find flock git grep \
        gzip hostname id install jq ln make mkdir mv nproc python3 readelf sed \
        sha256sum sort stat sync tar tee tr \
        uname wc xargs; do
        require_command "$name"
    done
    command -v aarch64-linux-gnu-gcc >/dev/null 2>&1 || \
        die "aarch64-linux-gnu-gcc is missing; local build provisioning is incomplete"

    local observed_hostname free_kib required_kib
    [ "$(id -un)" = "ccheever" ] || die "run as ccheever, not $(id -un)"
    observed_hostname="$(hostname -s)"
    [ "$observed_hostname" = "$EXPECTED_HOSTNAME" ] || \
        die "wrong host: expected $EXPECTED_HOSTNAME, got $observed_hostname"
    free_kib="$(df -Pk /home/ccheever | awk 'NR == 2 {print $4}')"
    required_kib="$(( ${MIN_FREE_GIB:-100} * 1024 * 1024 ))"
    [ "$free_kib" -ge "$required_kib" ] || \
        die "insufficient free space: need ${MIN_FREE_GIB:-100} GiB under /home/ccheever"

    [ "$(command -v adb)" = "$GUARD_BIN/adb" ]
    [ "$(command -v fastboot)" = "$GUARD_BIN/fastboot" ]
    [ "$(command -v insmod)" = "$GUARD_BIN/insmod" ]
    [ "$(command -v modprobe)" = "$GUARD_BIN/modprobe" ]

    for name in KERNEL_CONFIG ABI_SYMLIST STOCK_BOOT GOLDEN_IMAGE \
        SYSTEM_TRUSTED_KEYS D3_MODULE_LIST D3_AUX_INPUTS MUSL_CC \
        PREBUILT_EXACT_HOST_GATE PREBUILT_DRM_PROBE; do
        [ -f "${!name}" ] && [ ! -L "${!name}" ] || die "$name is not a plain local file: ${!name}"
    done
    for name in EXPOSE_ROOT EXACT_ROOT KERNEL_BASE_DIR KERNEL_OUT \
        VENDOR_ARCHIVE D3_MODULE_DIR CLANG_DIR; do
        [ -d "${!name}" ] && [ ! -L "${!name}" ] || die "$name is not a local directory: ${!name}"
    done
    [ -d "$VENDOR_ARCHIVE/$vendor_modules_relative" ] || \
        die "vendor module directory is absent: $vendor_modules_relative"

    {
        printf 'script_version=%s\n' "$SCRIPT_VERSION"
        printf 'started_at_utc=%s\n' "$(utc_now)"
        printf 'hostname=%s\n' "$observed_hostname"
        printf 'machine_id_sha256=%s\n' "$(sha256sum /etc/machine-id | awk '{print $1}')"
        printf 'kernel=%s\n' "$(uname -srmo)"
        printf 'free_kib_home=%s\n' "$free_kib"
        printf 'minimum_free_gib=%s\n' "${MIN_FREE_GIB:-100}"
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
        sha256sum "$EXPOSE_ROOT/tools/noncredit-boot-assembler/acm-163-comparison-policy.json"
        sha256sum "$EXPOSE_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh"
        sha256sum "$EXPOSE_ROOT/tools/exact-native-host/Cargo.lock"
    } >"$EVIDENCE_DIR/sources.sha256"
    sources_check
    mark_complete sources "$EVIDENCE_DIR/sources.sha256" "Existing pristine Exact and Expose checkouts verified without fetch"
}

inputs_check() {
    [ "$(sha256sum "$GOLDEN_IMAGE" | awk '{print $1}')" = "$GOLDEN_SHA256" ] || return 1
    [ "$(sha256sum "$STOCK_BOOT" | awk '{print $1}')" = "$STOCK_BOOT_SHA256" ] || return 1
    [ "$(sha256sum "$SYSTEM_TRUSTED_KEYS" | awk '{print $1}')" = "$SYSTEM_TRUSTED_KEYS_SHA256" ] || return 1
    [ "$(git -C "$KERNEL_BASE_DIR" rev-parse HEAD)" = "$KERNEL_COMMIT" ] || return 1
    [ -f "$D3_AUX_INPUTS" ] || return 1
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
    [ -f "$LEAF_ROOT/leaf-artifacts.sha256" ] || return 1
    (cd / && sha256sum -c "$LEAF_ROOT/leaf-artifacts.sha256") >/dev/null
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

    aarch64-linux-gnu-gcc -static -Os -s -Wall -Wextra \
        -DEXPOSE_ENABLE_PMSG_EVIDENCE=1 -o "$ARTIFACT_DIR/expose-tool" \
        "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/payload/expose-tool.c"
    aarch64-linux-gnu-gcc -static -Os -s -Wall -Wextra \
        -DEXPOSE_INIT_TAG='"n-silver-rung1-exact-touch-v1-noncredit"' \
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
    local filename module_name module_arguments source_module
    while IFS=$'\t' read -r filename module_name module_arguments; do
        : "$module_arguments"
        [ -n "$filename" ] && [ -n "$module_name" ] || die "malformed D3 module row"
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
    aarch64-linux-gnu-gcc -static -Os -s -Wall -Wextra \
        '-DEXPOSE_NONCREDIT_ARTIFACT_NAME="n-silver-rung1-exact-touch-v1-noncredit-diagnostic"' \
        '-DEXPOSE_NONCREDIT_MODULE_ARCHIVE_BUILD="2603231635"' \
        '-DEXPOSE_NONCREDIT_INSTALLED_BUILD="2601281407"' \
        '-DEXPOSE_NONCREDIT_BUILD_RELATION="mismatch-acknowledged"' \
        "-DEXPOSE_NONCREDIT_MODULE_LIST_SHA256=\"$d3_sha\"" \
        "-DEXPOSE_NONCREDIT_MODULE_COUNT=$d3_count" \
        "-DEXPOSE_NONCREDIT_MODULE_SIG_PROTECT=$module_sig_protect_int" \
        -o "$ARTIFACT_DIR/expose-init" \
        "$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_init.c"

    vendor_relative="$(cat "$EVIDENCE_DIR/vendor-dlkm-relative.txt")"
    vendor_modules="$VENDOR_ARCHIVE/$vendor_relative"
    while IFS= read -r filename; do
        [ -n "$filename" ] || die "blank touch-module list row"
        [ -f "$vendor_modules/$filename" ] || die "vendor archive lacks $filename"
        install -m 0644 "$vendor_modules/$filename" "$MODULE_DIR/$filename"
    done <"$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load"
    install -m 0644 \
        "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung1-n-silver-exact-touch-target.rc" \
        "$ARTIFACT_DIR/expose-rc"
    install -m 0644 \
        "$EXPOSE_ROOT/src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load" \
        "$ARTIFACT_DIR/expose-focaltech-touch-modules.load"

    verify_vendor_module panel_event_notifier.ko 16312 9b4150523440efbf05364d613a4bb2701f16f2a502f259275a818cb5a084cb05
    verify_vendor_module touchpanel_event_notify.ko 12608 ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe
    verify_vendor_module hapticdrv.ko 151672 1b7acb4263e94801f61ee55e77b0565bc65e5056235a81aca78c158b17d4799a
    verify_vendor_module spi-msm-geni.ko 119192 d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd
    verify_vendor_module bootinfo.ko 53448 9e2ac3bfbbec139365ce49d19faefddff5ca67d99d226d9a645c158fb11495ba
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
    [ -f "$CANDIDATE_IMAGE" ] || return 1
    (cd / && sha256sum -c "$RUN_ROOT/candidate-image.sha256") >/dev/null
    python3 "$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_boot_assembler.py" \
        validate --manifest "$DECLARED_MANIFEST" >/dev/null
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
    export DECLARED_MANIFEST INPUT_PLAN

    python3 - "$DECLARED_MANIFEST" "$INPUT_PLAN" "$ARTIFACT_DIR" "$MODULE_DIR" "$D3_MATERIALIZED_DIR" <<'PY'
import hashlib
import json
import os
import sys
from pathlib import Path

manifest_path, plan_path, artifact_text, module_text, d3_text = map(Path, sys.argv[1:])
root = Path(os.environ["EXPOSE_ROOT"]).resolve(strict=True)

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

rows = [
    row(artifact_text / "expose-init", "/expose-init", "0755"),
    row(artifact_text / "expose-init-runtime", "/expose-init-runtime", "0755"),
    row(artifact_text / "expose-tool", "/expose-tool", "0755"),
    row(artifact_text / "expose-rc", "/expose-rc", "0644"),
    row(artifact_text / "expose-drm-probe", "/expose-drm-probe", "0755"),
    row(artifact_text / "expose-exact-native-host-gate", "/expose-exact-native-host-gate", "0755"),
    row(artifact_text / "expose-modules.load", "/expose-modules.load", "0444"),
    row(artifact_text / "expose-focaltech-touch-modules.load", "/expose-focaltech-touch-modules.load", "0444"),
    row(module_text / "expose_sgm_force_regulators.ko", "/expose-extra-modules/expose_sgm_force_regulators.ko", "0444"),
]
for name in ("panel_event_notifier.ko", "touchpanel_event_notify.ko", "hapticdrv.ko", "spi-msm-geni.ko", "bootinfo.ko", "ft3683g.ko"):
    rows.append(row(module_text / name, "/expose-extra-modules/" + name, "0444"))

load_lines = (artifact_text / "expose-modules.load").read_text(encoding="ascii").splitlines()
for number, line in enumerate(load_lines, 1):
    fields = line.split("\t")
    if len(fields) != 3 or not fields[0] or not fields[1]:
        raise SystemExit(f"malformed module list line {number}")
    rows.append(row(d3_text / fields[0], "/lib/modules/" + fields[0], "0444"))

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
        source = entry["source"]
        output.write(f'{source["path"]}\t{entry["destination"]}\t{entry["mode"]}\t{source["size"]}\t{source["sha256"]}\n')

def pin(name):
    path, data = plain(os.environ[name])
    return {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}

sig_protect = os.environ["MODULE_SIG_PROTECT"]
if sig_protect not in ("true", "false"):
    raise SystemExit("MODULE_SIG_PROTECT must be true or false")
manifest = {
    "schema_version": 1,
    "artifact": {"name": "n-silver-rung1-exact-touch-v1-noncredit-diagnostic", "probe_tag": "n-silver-rung1-exact-touch-v1-noncredit"},
    "claims": {"image_class": "noncredit-diagnostic", "llp_0137_item_12_qualified": False, "llp_0147_developer_pixel_proof": False, "llp_0151_credit": False},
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
        "rdinit=/expose-init", "init=/expose-init", "expose.probe=n-silver-rung1-exact-touch-v1-noncredit", "panic=30",
        "ramoops.mem_address=0xaffbff000", "ramoops.mem_size=0x400000", "ramoops.record_size=0",
        "ramoops.console_size=0x200000", "ramoops.pmsg_size=0x200000", "ramoops.ftrace_size=0", "ramoops.mem_type=2",
    ]},
    "module_loading": {"force_load": False, "list_path": "/expose-modules.load", "module_root": "/lib/modules", "ordered_count": len(load_lines)},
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
    python3 "$assembler" validate --manifest "$DECLARED_MANIFEST"
    local attempt
    attempt="$RUN_ROOT/noncredit-image-output.attempt-$(date -u +%Y%m%dT%H%M%SZ)-$$"
    python3 "$assembler" assemble --manifest "$DECLARED_MANIFEST" --output-dir "$attempt"
    local attempt_candidate="$attempt/n-silver-rung1-exact-touch-v1-noncredit-diagnostic.noncredit-diagnostic.boot.img"
    [ -f "$attempt_candidate" ] || die "assembler did not emit the candidate image"
    mv "$attempt" "$OUTPUT_DIR"
    sha256sum "$CANDIDATE_IMAGE" >"$RUN_ROOT/candidate-image.sha256"
    assembly_check
    mark_complete assembly "$RUN_ROOT/candidate-image.sha256" "Full source-kernel image assembled under fail-closed noncredit contract"
}

comparison_check() {
    [ -f "$COMPARISON_JSON" ] || return 1
    [ -f "$RUN_ROOT/acm-163-structural.json" ] || return 1
    [ -f "$RUN_ROOT/candidate-structural-readback.json" ] || return 1
    [ -f "$EVIDENCE_DIR/comparison-outcome.txt" ] || return 1
    sha256sum -c "$EVIDENCE_DIR/comparison-outputs.sha256" >/dev/null
}

comparison_body() {
    local assembler="$EXPOSE_ROOT/tools/noncredit-boot-assembler/noncredit_boot_assembler.py"
    local policy="$EXPOSE_ROOT/tools/noncredit-boot-assembler/acm-163-comparison-policy.json"
    archive_partial "$RUN_ROOT/acm-163-structural.json" golden-inspection
    archive_partial "$RUN_ROOT/candidate-structural-readback.json" candidate-inspection
    archive_partial "$COMPARISON_JSON" comparison
    python3 "$assembler" inspect --image "$GOLDEN_IMAGE" --output "$RUN_ROOT/acm-163-structural.json"
    python3 "$assembler" inspect --image "$CANDIDATE_IMAGE" --output "$RUN_ROOT/candidate-structural-readback.json"
    local comparison_rc
    set +e
    python3 "$assembler" compare --golden "$GOLDEN_IMAGE" --candidate "$CANDIDATE_IMAGE" \
        --policy "$policy" --output "$COMPARISON_JSON"
    comparison_rc=$?
    set -e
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
    [ -f "$REPORT_FILE" ] && [ -f "$EVIDENCE_DIR/summary.txt" ]
}

summary_body() {
    printf 'report=%s\ncompleted_at_utc=%s\n' "$REPORT_FILE" "$(utc_now)" >"$EVIDENCE_DIR/summary.txt"
    mark_complete summary "$EVIDENCE_DIR/summary.txt" "Single JSON report written"
    generate_report
}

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
