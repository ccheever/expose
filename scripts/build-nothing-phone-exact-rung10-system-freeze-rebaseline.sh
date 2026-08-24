#!/bin/bash
# Expose OS - rebuild N-SILVER Rung 10 from the RECOVERED initramfs template
# (extracted from the candidate-330 boot.img after the builder disk-cleanup wiped
# the from-290-291 template) with real Linux
# suspend-to-idle and a phone-driven USB session drop around the bounded
# freeze interval. Nobody touches the cable: the resident Exact host writes
# `none` to dwc3-msm's `mode` attribute, which clears the same session inputs a
# VBUS removal clears, so the vendor controller idles into LPM and its PM
# `prepare` hook admits freeze. After wake the host writes `peripheral`, the
# pinned Minisforum re-enumerates the same ACM function and sends its
# serial-bound token, and the host replays its retained checkpoint set.
#
# This is a software-only (unattended) diagnostic cycle. It does not award
# rung-10 attended credit; it exists to exercise and attribute the freeze/wake
# mechanism without the attended coordination that blocked candidates 318-327.
#
# @ref LLP 0157#10-suspend-and-wake — Linux device PM owns display quiesce and
# resume while Exact's process, state, and framebuffer remain resident; rtc0
# supplies the bounded wake and the phone's own dwc3-msm session drop replaces
# the attended tether removal that otherwise keeps the controller busy.
# @ref LLP 0126#nothing-phone-fleet — the artifact remains N-SILVER-specific.

set -euo pipefail

SOURCE_LABEL="bootimg-exactphone-n-silver-rung10-rebaseline-recovered"
SOURCE_BOOT_SHA256="fc625ea48b764946fe2e6fe8dff954251da50a6fc7bdc9e2d470fbb1dfc49c4d"
SOURCE_INIT_SHA256="71e88448d601f607911823fc72addd05f711506bc593990a98946334c500c5da"
SOURCE_TOOL_SHA256="a9ee3ff412d0fff5bce923d1fc0fb97dc02f961dd17ed73a66ca89aea7bfa543"
SOURCE_HOST_SHA256="b7153014a3f1e198339d64ea796b30e271f73c7bf610e24666fadd74440d2e40"
SOURCE_PAYLOAD_SHA256="04673e5b28cbac14f0d0215e22aa63921b13ce289b76448274b0cee1d13ab12c"
SOURCE_MODULE_LIST_SHA256="98cd850a5932744319db1f4faf4444a1eaf7be235aba3c2319fdaceb03c10495"
BASE_INIT_SOURCE_COMMIT="c2b5bcecdefbbb0b215599554605aefeca97a93d"
BASE_INIT_SOURCE_SHA256="12edc66f693204c854ae46133544c3a83a6553c8808eed4aa6cfae234b3be871"
REPRODUCED_INIT_SHA256="c8d706839ed7dd07e8fb737b4d0ffda5abb08615423d9b8a76acb6d39296e499"
INTEGRATED_INIT_SHA256="${INTEGRATED_INIT_SHA256:-PENDING}"
HOST_INPUT_SHA256="${HOST_INPUT_SHA256:-PENDING}"
PAYLOAD_INPUT_SHA256="04673e5b28cbac14f0d0215e22aa63921b13ce289b76448274b0cee1d13ab12c"
INIT_PATCH_SHA256="1737b83823f9fb92bd29746c9450b7b429a2a81c52eb770987ec0df40502503c"
INIT_OUTPUT_PATCH_SHA256="507cd9786e79c1720ebe726da3d173be457f9841f843ebba96d7f1d21c8ad9a2"
USB_LINK_POLICY="phone-self-disconnect"
SUSPEND_STATE="${SUSPEND_STATE:-freeze}"
PM_TEST="${PM_TEST:-none}"
RESUME_REINIT="${RESUME_REINIT:-off}"
BASE_KERNEL_COMMIT="3637f4904cf55eb3e7eccb9d747d754a4e199740"

IMAGE_NUMBER="${IMAGE_NUMBER:-328}"
OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-silver-rung10-system-freeze-self-disconnect-$IMAGE_NUMBER}"
EXPOSE_INIT_TAG="${EXPOSE_INIT_TAG:-exactphone-n-silver-rung10-system-freeze-self-disconnect-$IMAGE_NUMBER}"
BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
REPO_ROOT="${REPO_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
BASE_INIT_GIT_ROOT="${BASE_INIT_GIT_ROOT:-$REPO_ROOT}"
SOURCE_DIR="$BUILD_ROOT/probes/nothing-4a-pro/$SOURCE_LABEL"
SOURCE_ROOT="$BUILD_ROOT/initramfs/nothing-$SOURCE_LABEL/root"
NEW_ROOT="$BUILD_ROOT/initramfs/nothing-$OUTPUT_LABEL/root"
OUTPUT_DIR="$BUILD_ROOT/probes/nothing-4a-pro/$OUTPUT_LABEL"
HOST_BINARY="${HOST_BINARY:-$BUILD_ROOT/rung10/artifacts/expose-exact-native-host-gate-$IMAGE_NUMBER}"
PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung10-n-silver-suspend-wake-target.rc"
INIT_PATCH="$REPO_ROOT/scripts/init-patches/n-silver-rung10-stage0-kmsg-replay.patch"
INIT_OUTPUT_PATCH="$REPO_ROOT/scripts/init-patches/n-silver-rung10-stage0-output-replay-self-disconnect.patch"
BASE_KERNEL_OUT="$BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163"
KERNEL_BASE="$BUILD_ROOT/kernel/android-common-6.6-2025-07_r10"
STOCK_BOOT="$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img"
TRUSTED_KEY="$BUILD_ROOT/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem"
CLANG_DIR="$BUILD_ROOT/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"

die() { echo "ERROR: $*" >&2; exit 1; }
require_file() { [ -f "$1" ] || die "missing file: $1"; }
require_sha256() {
    local path="$1" expected="$2" actual
    require_file "$path"
    actual="$(sha256sum "$path" | awk '{ print $1 }')"
    [ "$actual" = "$expected" ] ||
        die "SHA-256 mismatch for $path: expected $expected, got $actual"
}

command -v jq >/dev/null 2>&1 || die "jq is required"
command -v patch >/dev/null 2>&1 || die "patch is required"
command -v "$AARCH64_CC" >/dev/null 2>&1 || die "AArch64 C compiler is required: $AARCH64_CC"
command -v readelf >/dev/null 2>&1 || die "readelf is required"
command -v aarch64-linux-gnu-strip >/dev/null 2>&1 ||
    die "aarch64-linux-gnu-strip is required"
[ "$(git -C "$BASE_INIT_GIT_ROOT" rev-parse "$BASE_INIT_SOURCE_COMMIT^{commit}")" = "$BASE_INIT_SOURCE_COMMIT" ] ||
    die "known-good rung-10 PID1 source commit is unavailable"
[ "$(git -C "$BASE_INIT_GIT_ROOT" show "$BASE_INIT_SOURCE_COMMIT:src/phase0/nothing-builtin-init/expose-init.c" |
        sha256sum | awk '{ print $1 }')" = "$BASE_INIT_SOURCE_SHA256" ] ||
    die "known-good rung-10 PID1 source identity changed"
require_sha256 "$SOURCE_DIR/boot.img" "$SOURCE_BOOT_SHA256"
require_sha256 "$SOURCE_ROOT/expose-init" "$SOURCE_INIT_SHA256"
require_sha256 "$SOURCE_ROOT/expose-tool" "$SOURCE_TOOL_SHA256"
require_sha256 "$SOURCE_ROOT/expose-exact-native-host-gate" "$SOURCE_HOST_SHA256"
require_sha256 "$SOURCE_ROOT/expose-rc" "$SOURCE_PAYLOAD_SHA256"
require_sha256 "$SOURCE_ROOT/expose-modules.load" "$SOURCE_MODULE_LIST_SHA256"
if [ "$HOST_INPUT_SHA256" = PENDING ]; then
    echo "NOTE: host input SHA-256 (pin it): $(sha256sum "$HOST_BINARY" | awk '{ print $1 }')"
else
    require_sha256 "$HOST_BINARY" "$HOST_INPUT_SHA256"
fi
require_sha256 "$PAYLOAD" "$PAYLOAD_INPUT_SHA256"
require_sha256 "$INIT_PATCH" "$INIT_PATCH_SHA256"
require_sha256 "$INIT_OUTPUT_PATCH" "$INIT_OUTPUT_PATCH_SHA256"
file "$HOST_BINARY" | grep -q 'ARM aarch64' || die "Exact host is not aarch64"
file "$HOST_BINARY" | grep -q 'statically linked' || die "Exact host is not static"
[ ! -e "$NEW_ROOT" ] || die "refusing to reuse integration root: $NEW_ROOT"
[ ! -e "$OUTPUT_DIR" ] || die "refusing to reuse output directory: $OUTPUT_DIR"

mkdir -p "$(dirname "$NEW_ROOT")" "$OUTPUT_DIR/integration-evidence"
cp -a "$SOURCE_ROOT" "$NEW_ROOT"

tmp_init_source="$(mktemp --suffix=.c)"
trap 'rm -f "$tmp_init_source"' EXIT
git -C "$BASE_INIT_GIT_ROOT" show \
    "$BASE_INIT_SOURCE_COMMIT:src/phase0/nothing-builtin-init/expose-init.c" \
    >"$tmp_init_source"

compile_stage0_init() {
    local tag="$1" source_file="$2" output_file="$3"
    shift 3
    "$AARCH64_CC" -x c -static -Os -s -Wall -Wextra \
        "-DEXPOSE_INIT_TAG=\"$tag\"" \
        -DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1 \
        -DEXPOSE_STAGE0_DWELL_SECONDS=10 \
        -DEXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER=1 \
        -DEXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE=1 \
        -DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1 \
        -DEXPOSE_ENABLE_STAGE0_EXPLICIT_DEV=1 \
        -DEXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES=1 \
        -DEXPOSE_MODULE_LOAD_PASSES=1 \
        '-DEXPOSE_EXTRA_MODULE_BASE_DIR="/expose-extra-modules"' \
        -DEXPOSE_ENABLE_STAGE0_STORAGE_PROBE=1 \
        -DEXPOSE_ENABLE_STAGE0_CONTROL_PLANE=1 \
        -DEXPOSE_STAGE0_CONTROL_SECONDS=600 \
        -DEXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS=0 \
        -DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1 \
        -DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1 \
        -DEXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE=1 \
        -DEXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS=5 \
        -DEXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG=1 \
        -DEXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS=1 \
        -DEXPOSE_ENABLE_STAGE0_PAYLOAD=1 \
        "$@" \
        -o "$output_file" \
        "$source_file"
}

reproduced_init="$OUTPUT_DIR/integration-evidence/expose-init-reproduced-289"
compile_stage0_init \
    exactphone-n-silver-rung10-suspend-wake-from-acm163-289 \
    "$tmp_init_source" "$reproduced_init"
require_sha256 "$reproduced_init" "$REPRODUCED_INIT_SHA256"

patch --batch --forward "$tmp_init_source" "$INIT_PATCH"
patch --dry-run --batch --reverse "$tmp_init_source" "$INIT_PATCH" >/dev/null
patch --batch --forward "$tmp_init_source" "$INIT_OUTPUT_PATCH"
patch --dry-run --batch --reverse "$tmp_init_source" "$INIT_OUTPUT_PATCH" >/dev/null
patched_init_source="$OUTPUT_DIR/integration-evidence/expose-init-rung10-kmsg-replay.c"
install -m 0644 "$tmp_init_source" "$patched_init_source"
compile_stage0_init "$EXPOSE_INIT_TAG" "$tmp_init_source" "$NEW_ROOT/expose-init" \
    -DEXPOSE_ENABLE_STAGE0_RUNG10_KMSG_REPLAY=1
if [ "$INTEGRATED_INIT_SHA256" = PENDING ]; then
    echo "NOTE: integrated PID1 SHA-256 (pin it): $(sha256sum "$NEW_ROOT/expose-init" | awk '{ print $1 }')"
else
    require_sha256 "$NEW_ROOT/expose-init" "$INTEGRATED_INIT_SHA256"
fi
file "$NEW_ROOT/expose-init" | grep -q 'ARM aarch64' || die "integrated PID1 is not aarch64"
file "$NEW_ROOT/expose-init" | grep -q 'statically linked' || die "integrated PID1 is not static"
! readelf -l "$NEW_ROOT/expose-init" | grep -q INTERP || die "integrated PID1 has PT_INTERP"
strings "$NEW_ROOT/expose-init" | grep -F 'event=stage0_rung10_kmsg record=' >/dev/null ||
    die "integrated PID1 lacks rung-10 kernel replay marker"
strings "$NEW_ROOT/expose-init" | grep -F 'event=stage0_rung10_output record=' >/dev/null ||
    die "integrated PID1 lacks rung-10 output replay marker"

strings "$NEW_ROOT/expose-init" | grep -F 'EXACTPHONE suspend=usb-link-self-' >/dev/null ||
    die "integrated PID1 lacks the self-disconnect replay needle"

install -m 0755 "$HOST_BINARY" "$NEW_ROOT/expose-exact-native-host-gate"
aarch64-linux-gnu-strip "$NEW_ROOT/expose-exact-native-host-gate"
strings "$NEW_ROOT/expose-exact-native-host-gate" | grep -F 'suspend=usb-link-self-disconnect-begin' >/dev/null ||
    die "Exact host lacks the self-disconnect transaction"
strings "$NEW_ROOT/expose-exact-native-host-gate" | grep -F '/expose-rung10-usb-link-policy' >/dev/null ||
    die "Exact host does not read the image USB link policy"
strings "$NEW_ROOT/expose-exact-native-host-gate" | grep -F '/expose-rung10-suspend-state' >/dev/null ||
    die "Exact host does not read the image suspend state"
strings "$NEW_ROOT/expose-exact-native-host-gate" | grep -F '/expose-rung10-pm-test' >/dev/null ||
    die "Exact host does not read the image pm_test level"
strings "$NEW_ROOT/expose-exact-native-host-gate" | grep -F '/expose-rung10-resume-reinit' >/dev/null ||
    die "Exact host does not read the image resume-reinit flag"
install -m 0644 "$PAYLOAD" "$NEW_ROOT/expose-rc"
# The image, not the payload interpreter, selects the USB link policy. The
# host reads this fixed root path only under system-freeze stage0 runs.
printf '%s\n' "$USB_LINK_POLICY" >"$NEW_ROOT/expose-rung10-usb-link-policy"
chmod 0644 "$NEW_ROOT/expose-rung10-usb-link-policy"
# The image also selects the /sys/power/state string (freeze | mem). Candidate
# 328 proved freeze enters s2idle but rtc0 does not wake it there; mem (deep/S3)
# uses the Qualcomm PDC wake path.
printf '%s\n' "$SUSPEND_STATE" >"$NEW_ROOT/expose-rung10-suspend-state"
chmod 0644 "$NEW_ROOT/expose-rung10-suspend-state"
# Optional non-wedging suspend-depth probe. When set to a pm_test level
# (freezer|devices|platform|processors|core) the suspend auto-resumes after
# ~5s with no wake source; "none" performs a real suspend that needs a wake.
printf '%s\n' "$PM_TEST" >"$NEW_ROOT/expose-rung10-pm-test"
chmod 0644 "$NEW_ROOT/expose-rung10-pm-test"
# Candidate 332+: force a full CRTC disable->re-enable modeset after resume to
# re-init the DSI panel (fixes the 331 resume hang). off = plain flip (331).
printf '%s\n' "$RESUME_REINIT" >"$NEW_ROOT/expose-rung10-resume-reinit"
chmod 0644 "$NEW_ROOT/expose-rung10-resume-reinit"

{
    sha256sum \
        "$SOURCE_DIR/boot.img" \
        "$SOURCE_ROOT/expose-init" \
        "$SOURCE_ROOT/expose-tool" \
        "$SOURCE_ROOT/expose-exact-native-host-gate" \
        "$SOURCE_ROOT/expose-rc" \
        "$SOURCE_ROOT/expose-modules.load" \
        "$INIT_PATCH" \
        "$INIT_OUTPUT_PATCH" \
        "$reproduced_init" \
        "$patched_init_source" \
        "$HOST_BINARY" \
        "$PAYLOAD" \
        "$NEW_ROOT/expose-init" \
        "$NEW_ROOT/expose-exact-native-host-gate" \
        "$NEW_ROOT/expose-rc" \
        "$NEW_ROOT/expose-rung10-usb-link-policy" \
        "$NEW_ROOT/expose-rung10-suspend-state" \
        "$NEW_ROOT/expose-rung10-pm-test" \
        "$NEW_ROOT/expose-rung10-resume-reinit"
} >"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
integration_manifest_sha256="$(
    sha256sum "$OUTPUT_DIR/integration-evidence/integration-inputs.sha256" |
        awk '{ print $1 }'
)"

jq \
    --arg artifact_name "${OUTPUT_LABEL}-noncredit-diagnostic" \
    --arg manifest_sha256 "$integration_manifest_sha256" \
    '.artifact_name = $artifact_name | .manifest_sha256 = $manifest_sha256' \
    "$SOURCE_ROOT/expose-noncredit-image.json" \
    >"$NEW_ROOT/expose-noncredit-image.json"
chmod 0644 "$NEW_ROOT/expose-noncredit-image.json"
cp "$0" "$OUTPUT_DIR/integration-evidence/"

# Optional: keep the kernel console alive across suspend/resume so ramoops
# captures the device suspend/resume sequence past the normal
# "Suspending console(s)" cutoff. Diagnostic only — it does not change PM
# behaviour, only visibility. Candidates 328-330 all went dark at that cutoff.
EXTRA_CMDLINE=""
if [ "${NO_CONSOLE_SUSPEND:-0}" = 1 ]; then
    EXTRA_CMDLINE=" no_console_suspend"
fi

PATH="$BUILD_ROOT/tools/bin:$PATH" \
KERNEL_BASE_DIR="$KERNEL_BASE" \
KERNEL_COMMIT="$BASE_KERNEL_COMMIT" \
KERNEL_CONFIG="$BASE_KERNEL_OUT/.config" \
ABI_SYMLIST="$BASE_KERNEL_OUT/abi_symbollist.raw" \
CLANG_DIR="$CLANG_DIR" \
SYSTEM_TRUSTED_KEYS="$TRUSTED_KEY" \
BUILTIN_INITRAMFS_DIR="$NEW_ROOT" \
BOOT_CMDLINE_APPEND="rdinit=/expose-init init=/expose-init expose.probe=$OUTPUT_LABEL panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2${EXTRA_CMDLINE}" \
DISABLE_MODULE_SIG_PROTECT=1 \
KBUILD_BUILD_USER=kleaf \
KBUILD_BUILD_HOST=expose-rung10-system-freeze \
KBUILD_BUILD_TIMESTAMP='Sat Aug 16 00:04:49 UTC 2025' \
MAKE_JOBS="${MAKE_JOBS:-72}" \
LABEL="$OUTPUT_LABEL" \
"$REPO_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh" \
    "$STOCK_BOOT" "$OUTPUT_DIR"

sha256sum "$OUTPUT_DIR/boot.img" >"$OUTPUT_DIR/boot.img.sha256"
echo "Built N-SILVER rung-10 system-freeze self-disconnect image:"
echo "  $OUTPUT_DIR/boot.img"
cat "$OUTPUT_DIR/boot.img.sha256"
