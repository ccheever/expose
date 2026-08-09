#!/bin/bash
# Expose OS - build the N-CLEAR SGM-force display discriminator from acm-163.
#
# @ref LLP 0162#3-unit-selection — a machine-decidable, held-window re-run of
# the SGM-force + RM69260 display path on N-CLEAR. Derived from the known-good
# acm-163 base (kernel + root + the proven expose-tool/drm-probe/SGM module);
# the ONLY change from the base is the display-hold payload rc. No Exact host,
# no touch/haptic/glyph, no partition write. stage0 noncredit.
# @ref issues/20260809-nclear-display-discriminator-rebuild.md — rationale and
# the marker set that makes the attended call decidable.

set -euo pipefail
export LC_ALL=C   # manifest sort order is a reproducibility pin (rung-4 lesson)

IMAGE_NUMBER="${IMAGE_NUMBER:-061d}"

BASE_LABEL="bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163"
BASE_BOOT_SHA256="0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee"
BASE_ROOT_MANIFEST_SHA256="74287756d0e62cd4e8ea1900181e09818e22a7efd66621c2433c7e10bcef2a4f"
BASE_KERNEL_COMMIT="3637f4904cf55eb3e7eccb9d747d754a4e199740"
BASE_KERNEL_IMAGE_SHA256="f0e0a8bd1dd8ded9ce5ebe532054730ad71f333fbbcc3a95efb4f703e3b32cdd"
BASE_INIT_SOURCE_COMMIT="c2b5bcecdefbbb0b215599554605aefeca97a93d"
BASE_INIT_SOURCE_SHA256="12edc66f693204c854ae46133544c3a83a6553c8808eed4aa6cfae234b3be871"
BASE_INIT_BINARY_SHA256="f8311a6e9005f18534cbf2f76a5eb6de2cae8f4ffb49834890bc90c4172d762a"
BASE_MODULE_LIST_SHA256="98cd850a5932744319db1f4faf4444a1eaf7be235aba3c2319fdaceb03c10495"
# Base drm-probe and SGM module are reused verbatim. The base acm-163 expose-tool
# is NOT: it lacks the drm-core-state/drm-target-smoke DRM-commit dispatch handlers
# this display probe needs (they live in the current reconciled tool). We install
# the current expose-tool (reproducible from source) over the base one.
BASE_DRM_PROBE_SHA256="00707e9de62a97336c99fee918e05307f7d6bd2e1ae1fda8f350695cf013eb6b"
BASE_SGM_MODULE_SHA256="d09028a1d3a37c67ef09868689e244102065bceb6aa944c4a78e86872055a191"
# Current reconciled expose-tool (aarch64-linux-gnu-gcc 13.3.0 -static -Os -s
# -Wall -Wextra from repo src); supports the DRM-commit + SGM directives.
EXPOSE_TOOL_SHA256="${EXPOSE_TOOL_SHA256:-8ed399b4c7b39bfee24f4b42065ebdda359a917ec66f0d8e7be7dbe09a75393c}"
EXPOSE_TOOL="${EXPOSE_TOOL:-/home/ccheever/n-silver-s1b-7a-input/expose-tool}"

EXPOSE_INIT_TAG="nclear-sgm-display-hold-from-acm163-${IMAGE_NUMBER}"
OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-nclear-sgm-display-hold-from-acm163-${IMAGE_NUMBER}}"

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
REPO_ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
BASE_ARTIFACT="$BUILD_ROOT/probes/nothing-4a-pro/$BASE_LABEL"
BASE_ROOT="$BUILD_ROOT/initramfs/nothing-$BASE_LABEL/root"
BASE_KERNEL_OUT="$BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-$BASE_LABEL"
NEW_ROOT="$BUILD_ROOT/initramfs/nothing-$OUTPUT_LABEL/root"
OUTPUT_DIR="$BUILD_ROOT/probes/nothing-4a-pro/$OUTPUT_LABEL"
KERNEL_BASE="$BUILD_ROOT/kernel/android-common-6.6-2025-07_r10"
STOCK_BOOT="$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img"
TRUSTED_KEY="$BUILD_ROOT/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem"
CLANG_DIR="$BUILD_ROOT/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928"
PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-nclear-sgm-display-hold-target.rc"

die() {
    echo "ERROR: $*" >&2
    exit 1
}

require_file() {
    [ -f "$1" ] || die "missing file: $1"
}

require_sha256() {
    local path="$1"
    local expected="$2"
    local actual

    require_file "$path"
    actual="$(sha256sum "$path" | awk '{ print $1 }')"
    [ "$actual" = "$expected" ] ||
        die "SHA-256 mismatch for $path: expected $expected, got $actual"
}

command -v jq >/dev/null 2>&1 || die "jq is required"
[ "$(git -C "$KERNEL_BASE" rev-parse "$BASE_KERNEL_COMMIT^{commit}")" = "$BASE_KERNEL_COMMIT" ] ||
    die "known-good kernel commit is unavailable"
[ "$(git -C "$REPO_ROOT" rev-parse "$BASE_INIT_SOURCE_COMMIT^{commit}")" = "$BASE_INIT_SOURCE_COMMIT" ] ||
    die "known-good acm-163 init source commit is unavailable"
[ "$(git -C "$REPO_ROOT" show "$BASE_INIT_SOURCE_COMMIT:src/phase0/nothing-builtin-init/expose-init.c" |
        sha256sum | awk '{ print $1 }')" = "$BASE_INIT_SOURCE_SHA256" ] ||
    die "known-good acm-163 init source no longer has its recorded identity"
require_sha256 "$BASE_ARTIFACT/boot.img" "$BASE_BOOT_SHA256"
require_sha256 "$BASE_KERNEL_OUT/arch/arm64/boot/Image" "$BASE_KERNEL_IMAGE_SHA256"
require_sha256 "$BASE_ROOT/expose-init" "$BASE_INIT_BINARY_SHA256"
require_sha256 "$BASE_ROOT/expose-modules.load" "$BASE_MODULE_LIST_SHA256"
require_sha256 "$BASE_ROOT/drm-probe" "$BASE_DRM_PROBE_SHA256"
require_sha256 "$BASE_ROOT/expose-extra-modules/expose_sgm_force_regulators.ko" "$BASE_SGM_MODULE_SHA256"
require_sha256 "$EXPOSE_TOOL" "$EXPOSE_TOOL_SHA256"
require_file "$PAYLOAD"

# Directive support is verified authoritatively at the SOURCE level, not by
# introspecting the stripped ELF (compilers pool string literals, so a binary
# `strings` scan cannot distinguish a dispatched command from a pooled one). The
# pinned expose-tool (EXPOSE_TOOL_SHA256) is built from the repo source whose
# dispatch table the stage0 recipe gate validates this payload against; the base
# acm-163 tool was correctly rejected because its SOURCE lacked the DRM-commit
# handlers, not by a fragile string match.
if command -v python3 >/dev/null 2>&1 && [ -f "$REPO_ROOT/tools/stage0-check/validate.py" ]; then
    python3 - "$REPO_ROOT" "$PAYLOAD" <<'PYEOF' || die "payload failed stage0 dispatch validation"
import sys, os, json
repo, payload = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(repo, "tools", "stage0-check"))
import validate, cdispatch
d = cdispatch.parse_dispatch(os.path.join(repo, "src", "phase0", "nothing-builtin-init", "payload", "expose-tool.c"))
reg = json.load(open(os.path.join(repo, "tools", "stage0-check", "commands.json")))
m = validate.validate_recipe(payload, reg, d)
if m["errors"]:
    print("payload errors:", m["errors"], file=sys.stderr)
    sys.exit(1)
PYEOF
fi

tmp_manifest="$(mktemp)"
tmp_init_source="$(mktemp --suffix=.c)"
trap 'rm -f "$tmp_manifest" "$tmp_init_source"' EXIT
{
    echo "builtin_initramfs_manifest_version=2"
    echo "builtin_initramfs_dir=<normalized>"
    find "$BASE_ROOT" -printf '%M\t%s\t%P -> %l\n' | sort
    while IFS= read -r -d '' rel_path; do
        file_path="$BASE_ROOT/$rel_path"
        printf '%s  %s\n' "$(sha256sum "$file_path" | awk '{ print $1 }')" "$rel_path"
    done < <(cd "$BASE_ROOT" && find . -type f -printf '%P\0' | sort -z)
} >"$tmp_manifest"
[ "$(sha256sum "$tmp_manifest" | awk '{ print $1 }')" = "$BASE_ROOT_MANIFEST_SHA256" ] ||
    die "preserved acm-163 root no longer matches its build evidence"

[ ! -e "$NEW_ROOT" ] || die "refusing to reuse integration root: $NEW_ROOT"
[ ! -e "$OUTPUT_DIR" ] || die "refusing to reuse output directory: $OUTPUT_DIR"
mkdir -p "$(dirname "$NEW_ROOT")" "$OUTPUT_DIR/integration-evidence"
cp -a "$BASE_ROOT" "$NEW_ROOT"

git -C "$REPO_ROOT" show \
    "$BASE_INIT_SOURCE_COMMIT:src/phase0/nothing-builtin-init/expose-init.c" \
    >"$tmp_init_source"
"$AARCH64_CC" -x c -static -Os -s -Wall -Wextra \
    "-DEXPOSE_INIT_TAG=\"$EXPOSE_INIT_TAG\"" \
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
    -DEXPOSE_STAGE0_CONTROL_SECONDS=420 \
    -DEXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS=0 \
    -DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1 \
    -DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1 \
    -DEXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE=1 \
    -DEXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS=5 \
    -DEXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG=1 \
    -DEXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS=1 \
    -DEXPOSE_ENABLE_STAGE0_PAYLOAD=1 \
    -o "$NEW_ROOT/expose-init" \
    "$tmp_init_source"
integrated_init_sha256="$(sha256sum "$NEW_ROOT/expose-init" | awk '{ print $1 }')"

# Content changes from the base root: the display-hold payload rc, and the
# current expose-tool (for the DRM-commit directives the base tool lacks).
install -m 0644 "$PAYLOAD" "$NEW_ROOT/expose-rc"
install -m 0755 "$EXPOSE_TOOL" "$NEW_ROOT/expose-tool"

# The inherited drm-probe, SGM module, and module closure are unchanged.
require_sha256 "$NEW_ROOT/expose-tool" "$EXPOSE_TOOL_SHA256"
require_sha256 "$NEW_ROOT/drm-probe" "$BASE_DRM_PROBE_SHA256"
require_sha256 "$NEW_ROOT/expose-extra-modules/expose_sgm_force_regulators.ko" "$BASE_SGM_MODULE_SHA256"
module_list_sha256="$(sha256sum "$NEW_ROOT/expose-modules.load" | awk '{ print $1 }')"
[ "$(wc -l <"$NEW_ROOT/expose-modules.load")" -eq 171 ] ||
    die "inherited module closure is not exactly 171 rows"

{
    sha256sum \
        "$BASE_ARTIFACT/boot.img" \
        "$BASE_ROOT/expose-init" \
        "$NEW_ROOT/expose-init" \
        "$PAYLOAD" \
        "$NEW_ROOT/expose-tool" \
        "$NEW_ROOT/drm-probe" \
        "$NEW_ROOT/expose-extra-modules/expose_sgm_force_regulators.ko" \
        "$NEW_ROOT/expose-modules.load"
} >"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
{
    echo "variant=nclear-sgm-display-hold"
    echo "source_commit=$BASE_INIT_SOURCE_COMMIT"
    echo "integrated_binary_sha256=$integrated_init_sha256"
    echo "repo_commit=$(git -C "$REPO_ROOT" rev-parse HEAD)"
    echo "expose_tool_sha256=$EXPOSE_TOOL_SHA256"
    echo "delta_from_base=expose-rc(display-hold-payload)+expose-init(tag)+expose-tool(current-reconciled-for-drm-commit-directives)"
} >"$OUTPUT_DIR/integration-evidence/nclear-display-build-identity.txt"
integration_manifest_sha256="$(
    sha256sum "$OUTPUT_DIR/integration-evidence/integration-inputs.sha256" |
        awk '{ print $1 }'
)"

# Provenance / claim-ceiling marker. Nothing reads it at runtime (this image
# runs no Exact host), but it records the stage0-noncredit ceiling for audit.
jq -cn \
    --arg artifact_name "${OUTPUT_LABEL}-noncredit-diagnostic" \
    --arg manifest_sha256 "$integration_manifest_sha256" \
    --arg module_manifest_sha256 "$module_list_sha256" \
    '{
        archive_installed_build_relation: "mismatch-acknowledged",
        artifact_name: $artifact_name,
        image_class: "noncredit-diagnostic",
        installed_build: "2601281407",
        llp_0137_item_12_qualified: false,
        llp_0147_developer_pixel_proof: false,
        llp_0151_credit: false,
        manifest_sha256: $manifest_sha256,
        module_archive_build: "acm-163-base-171-row-vendor-closure",
        module_load_force: false,
        module_load_manifest_sha256: $module_manifest_sha256,
        module_load_ordered_count: 171,
        module_sig_protect: false,
        schema_version: 1
    }' >"$NEW_ROOT/expose-noncredit-image.json"
chmod 0644 "$NEW_ROOT/expose-noncredit-image.json"

cp "$0" "$OUTPUT_DIR/integration-evidence/"
cp "$BASE_ARTIFACT/boot.img.sha256" \
    "$OUTPUT_DIR/integration-evidence/known-good-boot.img.sha256"

PATH="$BUILD_ROOT/tools/bin:$PATH" \
KERNEL_BASE_DIR="$KERNEL_BASE" \
KERNEL_COMMIT="$BASE_KERNEL_COMMIT" \
KERNEL_CONFIG="$BASE_KERNEL_OUT/.config" \
ABI_SYMLIST="$BASE_KERNEL_OUT/abi_symbollist.raw" \
CLANG_DIR="$CLANG_DIR" \
SYSTEM_TRUSTED_KEYS="$TRUSTED_KEY" \
BUILTIN_INITRAMFS_DIR="$NEW_ROOT" \
BOOT_CMDLINE_APPEND="rdinit=/expose-init init=/expose-init expose.probe=$OUTPUT_LABEL panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2" \
DISABLE_MODULE_SIG_PROTECT=1 \
KBUILD_BUILD_USER=kleaf \
KBUILD_BUILD_HOST=expose-d3-sgm-vblank \
KBUILD_BUILD_TIMESTAMP='Sat Aug 16 00:04:49 UTC 2025' \
MAKE_JOBS="${MAKE_JOBS:-48}" \
LABEL="$OUTPUT_LABEL" \
"$REPO_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh" \
    "$STOCK_BOOT" "$OUTPUT_DIR"

sha256sum "$OUTPUT_DIR/boot.img" >"$OUTPUT_DIR/boot.img.sha256"
echo "Built N-CLEAR SGM-force display discriminator from known-good acm-163 baseline:"
echo "  $OUTPUT_DIR/boot.img"
cat "$OUTPUT_DIR/boot.img.sha256"
