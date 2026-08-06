#!/bin/bash
# Expose OS - integrate real Exact touch into the known-good acm-163 image.
#
# @ref LLP 0157#1-tappable-counter-with-haptic-feedback — the first physical
# input lane is N-SILVER and the event must come from the real fts_ts evdev.
# @ref docs/nothing-rung1-boot-failure-investigation.md#failure-localized-the-bootloader-initrd-overlay-does-not-complete —
# rung-1 never reached userspace, so this build deliberately inherits the
# acm-163 kernel/config/root instead of the failed rung-1 image.

set -euo pipefail

REAL_TOUCH_IMPLEMENTATION_COMMIT="3ba8a5f5e502dbd84ba2a4ad10457aecfe28c7e3"
BASE_LABEL="bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163"
BASE_BOOT_SHA256="0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee"
BASE_ROOT_MANIFEST_SHA256="74287756d0e62cd4e8ea1900181e09818e22a7efd66621c2433c7e10bcef2a4f"
BASE_KERNEL_COMMIT="3637f4904cf55eb3e7eccb9d747d754a4e199740"
BASE_KERNEL_IMAGE_SHA256="f0e0a8bd1dd8ded9ce5ebe532054730ad71f333fbbcc3a95efb4f703e3b32cdd"
EXACT_HOST_SHA256="2087b4793ce1431e32c0b98f7e47b73c1b233887547f8020ff8c30ca5743e9c2"
EXPOSE_TOOL_SHA256="09f5ad0394e8d854dda4cd41781b32173a20892a18eb596a627fa4d915ca2c5e"
TOUCH_NOTIFY_SHA256="ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe"
TOUCH_SPI_SHA256="d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd"
TOUCH_FT3683G_SHA256="182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600"
PAYLOAD_SHA256="6c287b36b2fe5502862394edef8722dbc11f6f6e0cc1947b95651bfd24341fb2"
TOUCH_LIST_SHA256="090457d4cb5b411ed5b266250dba7e010fb023cbe239b215308d10744c846af5"
BASE_MODULE_LIST_SHA256="98cd850a5932744319db1f4faf4444a1eaf7be235aba3c2319fdaceb03c10495"

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-silver-real-touch-from-acm163-169}"
INPUT_DIR="${EXACT_TOUCH_INPUT_DIR:?set EXACT_TOUCH_INPUT_DIR to the staged binary/module directory}"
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
PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung1-n-silver-exact-touch-target.rc"
TOUCH_LIST="$REPO_ROOT/src/phase0/nothing-builtin-init/modules/expose-focaltech-touch-modules.load"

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
git -C "$REPO_ROOT" merge-base --is-ancestor \
    "$REAL_TOUCH_IMPLEMENTATION_COMMIT" HEAD ||
    die "Expose checkout predates the real evdev-to-Exact implementation"
[ "$(git -C "$KERNEL_BASE" rev-parse "$BASE_KERNEL_COMMIT^{commit}")" = "$BASE_KERNEL_COMMIT" ] ||
    die "known-good kernel commit is unavailable"
require_sha256 "$BASE_ARTIFACT/boot.img" "$BASE_BOOT_SHA256"
require_sha256 "$BASE_KERNEL_OUT/arch/arm64/boot/Image" "$BASE_KERNEL_IMAGE_SHA256"
require_sha256 "$BASE_ROOT/expose-modules.load" "$BASE_MODULE_LIST_SHA256"
require_sha256 "$PAYLOAD" "$PAYLOAD_SHA256"
require_sha256 "$TOUCH_LIST" "$TOUCH_LIST_SHA256"
require_sha256 "$INPUT_DIR/expose-exact-native-host-gate" "$EXACT_HOST_SHA256"
require_sha256 "$INPUT_DIR/expose-tool" "$EXPOSE_TOOL_SHA256"
require_sha256 "$INPUT_DIR/touchpanel_event_notify.ko" "$TOUCH_NOTIFY_SHA256"
require_sha256 "$INPUT_DIR/spi-msm-geni.ko" "$TOUCH_SPI_SHA256"
require_sha256 "$INPUT_DIR/ft3683g.ko" "$TOUCH_FT3683G_SHA256"

tmp_manifest="$(mktemp)"
trap 'rm -f "$tmp_manifest"' EXIT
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

install -m 0755 "$INPUT_DIR/expose-tool" "$NEW_ROOT/expose-tool"
install -m 0755 "$INPUT_DIR/expose-exact-native-host-gate" \
    "$NEW_ROOT/expose-exact-native-host-gate"
install -m 0755 "$BASE_ROOT/drm-probe" "$NEW_ROOT/expose-drm-probe"
install -m 0644 "$PAYLOAD" "$NEW_ROOT/expose-rc"
install -m 0644 "$TOUCH_LIST" "$NEW_ROOT/expose-focaltech-touch-modules.load"
install -m 0644 "$INPUT_DIR/touchpanel_event_notify.ko" \
    "$NEW_ROOT/expose-extra-modules/touchpanel_event_notify.ko"
install -m 0644 "$INPUT_DIR/spi-msm-geni.ko" \
    "$NEW_ROOT/expose-extra-modules/spi-msm-geni.ko"
install -m 0644 "$INPUT_DIR/ft3683g.ko" \
    "$NEW_ROOT/expose-extra-modules/ft3683g.ko"

{
    sha256sum \
        "$BASE_ARTIFACT/boot.img" \
        "$BASE_ROOT/expose-init" \
        "$BASE_ROOT/expose-modules.load" \
        "$BASE_ROOT/drm-probe" \
        "$PAYLOAD" \
        "$TOUCH_LIST" \
        "$INPUT_DIR/expose-tool" \
        "$INPUT_DIR/expose-exact-native-host-gate" \
        "$INPUT_DIR/touchpanel_event_notify.ko" \
        "$INPUT_DIR/spi-msm-geni.ko" \
        "$INPUT_DIR/ft3683g.ko"
} >"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
integration_manifest_sha256="$(
    sha256sum "$OUTPUT_DIR/integration-evidence/integration-inputs.sha256" |
        awk '{ print $1 }'
)"

jq -cn \
    --arg artifact_name "${OUTPUT_LABEL}-noncredit-diagnostic" \
    --arg manifest_sha256 "$integration_manifest_sha256" \
    --arg module_manifest_sha256 "$BASE_MODULE_LIST_SHA256" \
    '{
        archive_installed_build_relation: "mismatch-acknowledged",
        artifact_name: $artifact_name,
        image_class: "noncredit-diagnostic",
        installed_build: "2601281407",
        llp_0137_item_12_qualified: false,
        llp_0147_developer_pixel_proof: false,
        llp_0151_credit: false,
        manifest_sha256: $manifest_sha256,
        module_archive_build: "2603231635",
        module_load_force: false,
        module_load_manifest_sha256: $module_manifest_sha256,
        module_load_ordered_count: 171,
        module_sig_protect: false,
        schema_version: 1
    }' >"$NEW_ROOT/expose-noncredit-image.json"
chmod 0644 "$NEW_ROOT/expose-noncredit-image.json"

cp "$0" "$OUTPUT_DIR/integration-evidence/"
cp "$BASE_ARTIFACT/integration-evidence/build-exactphone-163.sh" \
    "$OUTPUT_DIR/integration-evidence/known-good-build-exactphone-163.sh"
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
echo "Built real-touch image from known-good acm-163 baseline:"
echo "  $OUTPUT_DIR/boot.img"
cat "$OUTPUT_DIR/boot.img.sha256"
