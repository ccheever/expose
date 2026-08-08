#!/bin/bash
# Expose OS - integrate Exact Glyph, haptics, and real text into known-good acm-163.
#
# @ref LLP 0157#3-glyph — the identity-verified AW20144 LED-class node set as
# found receives one bounded whole-bank light/off pulse after an accepted tap.
# @ref LLP 0157#1-tappable-counter-with-haptic-feedback — the proven RT6010
# pulse follows that same accepted fts_ts tap.
# @ref LLP 0157#2-real-text — select the embedded Exposure Sans CPU rasterizer.
# @ref docs/nothing-rung1-boot-failure-investigation.md#failure-localized-the-bootloader-initrd-overlay-does-not-complete —
# rung-1 never reached userspace, so inherit the acm-163 kernel/config/root.

set -euo pipefail

REAL_TOUCH_IMPLEMENTATION_COMMIT="3ba8a5f5e502dbd84ba2a4ad10457aecfe28c7e3"
BASE_LABEL="bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163"
BASE_BOOT_SHA256="0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee"
BASE_ROOT_MANIFEST_SHA256="74287756d0e62cd4e8ea1900181e09818e22a7efd66621c2433c7e10bcef2a4f"
BASE_KERNEL_COMMIT="3637f4904cf55eb3e7eccb9d747d754a4e199740"
BASE_KERNEL_IMAGE_SHA256="f0e0a8bd1dd8ded9ce5ebe532054730ad71f333fbbcc3a95efb4f703e3b32cdd"
BASE_HAPTICDRV_SHA256="1b7acb4263e94801f61ee55e77b0565bc65e5056235a81aca78c158b17d4799a"
BASE_INIT_SOURCE_COMMIT="c2b5bcecdefbbb0b215599554605aefeca97a93d"
BASE_INIT_SOURCE_SHA256="12edc66f693204c854ae46133544c3a83a6553c8808eed4aa6cfae234b3be871"
BASE_INIT_BINARY_SHA256="f8311a6e9005f18534cbf2f76a5eb6de2cae8f4ffb49834890bc90c4172d762a"
EXPOSE_INIT_TAG="exactphone-n-silver-glyph-matrix-from-acm163-187"
# expose-init compiled from the acm-163 source with the image-187 tag
# (aarch64-linux-gnu-gcc 13.3.0 on expose-builder-nothing).
EXPOSE_INIT_SHA256="84b0913f4374cb6e754426a8d6807f1cb671a16f8a970404690176aacaf54ed1"
# Exact native host with the as-found Glyph arming contract, Rust 1.93.1
# static aarch64-unknown-linux-musl against immutable Exact fc8775a9.
EXACT_HOST_SHA256="ed90c0f1cd1d5d779ce3ebb604b92ffad0c399824b90de360bf6406c3d287943"
# expose-tool is unchanged from image 186.
EXPOSE_TOOL_SHA256="34b38cedb2a3e193913ccd603c74788254bdd7c0a2a9e1d0f0cc5c7b6d29f873"
TOUCH_NOTIFY_SHA256="ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe"
TOUCH_SPI_SHA256="d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd"
TOUCH_FT3683G_SHA256="182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600"
HAPTICDRV_SHA256="038b74b8c288d111fe7520e970e3c77d0661b7e0cb79a04f3be6070bab2d0992"
HAPTIC_CONFIG_SHA256="3e36b3f455f0d67135e94312533c4f70685d68d881e89406194b6c82540d815d"
GLYPH_LED_MODULE_SHA256="53df141e5edfe5db47dd921984057f8ed788f6bbea9ece8fafc36d5e42bc5e48"
PAYLOAD_SHA256="2c879215b5935c55f99991e6e0289a649f18fcf188805d0c7131ed43d1818e36"
TOUCH_LIST_SHA256="090457d4cb5b411ed5b266250dba7e010fb023cbe239b215308d10744c846af5"
BASE_MODULE_LIST_SHA256="98cd850a5932744319db1f4faf4444a1eaf7be235aba3c2319fdaceb03c10495"

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-silver-glyph-matrix-from-acm163-187}"
INPUT_DIR="${EXACT_RUNG3_INPUT_DIR:?set EXACT_RUNG3_INPUT_DIR to the staged input directory}"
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
PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung3-n-silver-glyph-target.rc"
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
[ "$(git -C "$REPO_ROOT" rev-parse "$BASE_INIT_SOURCE_COMMIT^{commit}")" = "$BASE_INIT_SOURCE_COMMIT" ] ||
    die "known-good acm-163 init source commit is unavailable"
[ "$(git -C "$REPO_ROOT" show "$BASE_INIT_SOURCE_COMMIT:src/phase0/nothing-builtin-init/expose-init.c" |
        sha256sum | awk '{ print $1 }')" = "$BASE_INIT_SOURCE_SHA256" ] ||
    die "known-good acm-163 init source no longer has its recorded identity"
require_sha256 "$BASE_ARTIFACT/boot.img" "$BASE_BOOT_SHA256"
require_sha256 "$BASE_KERNEL_OUT/arch/arm64/boot/Image" "$BASE_KERNEL_IMAGE_SHA256"
require_sha256 "$BASE_ROOT/expose-init" "$BASE_INIT_BINARY_SHA256"
require_sha256 "$BASE_ROOT/expose-modules.load" "$BASE_MODULE_LIST_SHA256"
require_sha256 "$BASE_ROOT/lib/modules/hapticdrv.ko" "$BASE_HAPTICDRV_SHA256"
require_sha256 "$PAYLOAD" "$PAYLOAD_SHA256"
require_sha256 "$TOUCH_LIST" "$TOUCH_LIST_SHA256"
require_sha256 "$INPUT_DIR/expose-exact-native-host-gate" "$EXACT_HOST_SHA256"
require_sha256 "$INPUT_DIR/expose-tool" "$EXPOSE_TOOL_SHA256"
require_sha256 "$INPUT_DIR/touchpanel_event_notify.ko" "$TOUCH_NOTIFY_SHA256"
require_sha256 "$INPUT_DIR/spi-msm-geni.ko" "$TOUCH_SPI_SHA256"
require_sha256 "$INPUT_DIR/ft3683g.ko" "$TOUCH_FT3683G_SHA256"
require_sha256 "$INPUT_DIR/hapticdrv.ko" "$HAPTICDRV_SHA256"
require_sha256 "$INPUT_DIR/haptic_config.bin" "$HAPTIC_CONFIG_SHA256"
require_sha256 "$INPUT_DIR/leds-aw20144.ko" "$GLYPH_LED_MODULE_SHA256"
[ "$(stat -c %s "$INPUT_DIR/haptic_config.bin")" -eq 357 ] ||
    die "the exact stock RT6010 config is not exactly 357 bytes"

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
require_sha256 "$NEW_ROOT/expose-init" "$EXPOSE_INIT_SHA256"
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
install -m 0644 "$INPUT_DIR/leds-aw20144.ko" \
    "$NEW_ROOT/expose-extra-modules/leds-aw20144.ko"
install -m 0644 "$INPUT_DIR/hapticdrv.ko" \
    "$NEW_ROOT/lib/modules/hapticdrv.ko"
install -D -m 0644 "$INPUT_DIR/haptic_config.bin" \
    "$NEW_ROOT/lib/firmware/haptic_config.bin"

grep -Fqx "hapticdrv.ko" "$NEW_ROOT/expose-modules.load" ||
    die "the inherited ordered closure no longer loads hapticdrv.ko"
if grep -Fqx "leds-qpnp-vibrator-ldo.ko" "$NEW_ROOT/expose-modules.load"; then
    die "the inherited ordered closure unexpectedly contains the QPNP fallback"
fi
module_list_sha256="$(sha256sum "$NEW_ROOT/expose-modules.load" | awk '{ print $1 }')"
[ "$(wc -l <"$NEW_ROOT/expose-modules.load")" -eq 171 ] ||
    die "integrated module closure is not exactly 171 rows"

{
    sha256sum \
        "$BASE_ARTIFACT/boot.img" \
        "$BASE_ROOT/expose-init" \
        "$BASE_ROOT/expose-modules.load" \
        "$BASE_ROOT/drm-probe" \
        "$NEW_ROOT/expose-init" \
        "$PAYLOAD" \
        "$TOUCH_LIST" \
        "$INPUT_DIR/expose-tool" \
        "$INPUT_DIR/expose-exact-native-host-gate" \
        "$INPUT_DIR/touchpanel_event_notify.ko" \
        "$INPUT_DIR/spi-msm-geni.ko" \
        "$INPUT_DIR/ft3683g.ko" \
        "$INPUT_DIR/hapticdrv.ko" \
        "$INPUT_DIR/haptic_config.bin" \
        "$INPUT_DIR/leds-aw20144.ko" \
        "$NEW_ROOT/expose-modules.load"
} >"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
{
    echo "source_commit=$BASE_INIT_SOURCE_COMMIT"
    echo "source_sha256=$BASE_INIT_SOURCE_SHA256"
    echo "reproduced_acm163_binary_sha256=$BASE_INIT_BINARY_SHA256"
    echo "integrated_binary_sha256=$EXPOSE_INIT_SHA256"
    echo "delta=artifact-tag,stage0-control-seconds:180-to-420,stage0-dwell-seconds:180-to-10"
} >"$OUTPUT_DIR/integration-evidence/expose-init-timing-delta.txt"
integration_manifest_sha256="$(
    sha256sum "$OUTPUT_DIR/integration-evidence/integration-inputs.sha256" |
        awk '{ print $1 }'
)"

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
        module_archive_build: "2603231635-plus-exact-2601281407-touch-haptics-glyph-config",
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
echo "Built combined Glyph/haptic/text image from known-good acm-163 baseline:"
echo "  $OUTPUT_DIR/boot.img"
cat "$OUTPUT_DIR/boot.img.sha256"
