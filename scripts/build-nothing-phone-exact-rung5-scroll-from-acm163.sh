#!/bin/bash
# Expose OS - integrate Exact DirectScroll and real text into known-good acm-163.
#
# This is the stage0/noncredit image-188 lane. It preserves the proven touch
# chain and embedded Exposure Sans rasterizer and admits no haptic or Glyph mode.
# @ref docs/nothing-rung1-boot-failure-investigation.md#failure-localized-the-bootloader-initrd-overlay-does-not-complete —
# rung-1 never reached userspace, so inherit the acm-163 kernel/config/root.

set -euo pipefail
# Preserve byte-for-byte sort/hash behavior from the reviewed image lineage.
export LC_ALL=C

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
EXPOSE_INIT_TAG="${EXPOSE_INIT_TAG:-exactphone-n-silver-scroll-from-acm163-193}" # The default preserves image 201; lane wrappers must pin their rebuilt identity.
# expose-init compiled from the acm-163 source with the image-188 tag
# (aarch64-linux-gnu-gcc 13.3.0 on expose-builder-nothing).
EXPOSE_INIT_SHA256="${EXPOSE_INIT_SHA256:-178554bc4f356dbfedea9ea553648a91eef3ca0fece1c9cd5ed887e84801dc84}"
# re-pinned 2026-08-11 to the rung-8 prove-sampled DRM present path (LLP 0163 /
# commit baca2dd; interior scroll frames flip-only, skipping the ~130ms
# writeback), reusing gate c438b484 (the exact-native-host built from 587cfb4
# against the same Exact 24c65ab5 direct-scroll lineage fc8775a9/7cabccac5f;
# run target is runtime-selected via EXPOSE_RUN_TARGET); image 201 successor to
# 193.
EXACT_COMMIT="${EXACT_COMMIT:-24c65ab5b6775602ecf82e17f579dc6d31ba0be5}"
EXACT_SOURCE_WORKTREE="${EXACT_SOURCE_WORKTREE:-/Users/ccheever/projects/exact-wt-rung5}"
EXACT_BRANCH="${EXACT_BRANCH:-expose-rung5-scroll-fc8775a9}"
EXACT_LINEAGE="${EXACT_LINEAGE:-fc8775a9a5+7cabccac5f+4c9752cd67+6a9c56ac13}"
INTEGRATION_DELTA="${INTEGRATION_DELTA:-artifact-tag,run-target:direct-scroll,stage0-control-seconds:180-to-420,stage0-dwell-seconds:180-to-10}"
EXACT_HOST_SHA256="${EXACT_HOST_SHA256:-c438b4848a5f5dde77ac889c6aba2f7d8fed25976d8d189608c58af177fb6931}"
EXPOSE_TOOL_SHA256="${EXPOSE_TOOL_SHA256:-85329d6913394c82f726322b13febe30716e94e9470721b20812157198d12db7}"
TOUCH_NOTIFY_SHA256="ac515744a3034c3798dc3afede00b98d04cc73caedfa419a1534cfff04e116fe"
TOUCH_SPI_SHA256="d72822dd8102cad2b9a0a98e9d8e4154898835f7e27a5d24332fa4178b4ce0fd"
TOUCH_FT3683G_SHA256="182cda93a804fa774818de776f602c9105641cdc71c134b82a4fac201b60f600"
PAYLOAD_SHA256="${PAYLOAD_SHA256:-c03b541c2e17be0882ac35ca260e6b418127bf71f7e51fa3e0502d716cd141f5}"
TOUCH_LIST_SHA256="090457d4cb5b411ed5b266250dba7e010fb023cbe239b215308d10744c846af5"
BASE_MODULE_LIST_SHA256="98cd850a5932744319db1f4faf4444a1eaf7be235aba3c2319fdaceb03c10495"

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-silver-scroll-from-acm163-201}"
INSTALLED_BUILD="${INSTALLED_BUILD:-2601281407}"
MODULE_ARCHIVE_BUILD="${MODULE_ARCHIVE_BUILD:-2603231635-plus-exact-2601281407-touch}"
ARCHIVE_INSTALLED_BUILD_RELATION="${ARCHIVE_INSTALLED_BUILD_RELATION:-mismatch-acknowledged}"
PAYLOAD_RELATIVE="${PAYLOAD_RELATIVE:-src/phase0/nothing-builtin-init/payload/expose-rung5-n-silver-scroll-target.rc}"
STOCK_MODULE_DIR="${STOCK_MODULE_DIR:-}"
REPLACE_CHANGED_STOCK_MODULES="${REPLACE_CHANGED_STOCK_MODULES:-0}"
MODULE_SIGNING_CERTS_STATE_DIR="${MODULE_SIGNING_CERTS_STATE_DIR:-}"
STOCK_BOOT_SHA256="${STOCK_BOOT_SHA256:-}"
EXPOSE_INIT_MODE="${EXPOSE_INIT_MODE:-poll}"
EXPOSE_STAGE0_DWELL_SECONDS_VALUE="${EXPOSE_STAGE0_DWELL_SECONDS_VALUE:-10}"
EXPOSE_RAMOOPS_CMDLINE="${EXPOSE_RAMOOPS_CMDLINE:-1}"
EXPOSE_INIT_SOURCE_PATCH="${EXPOSE_INIT_SOURCE_PATCH:-}"
EXPOSE_INIT_SOURCE_PATCH_SHA256="${EXPOSE_INIT_SOURCE_PATCH_SHA256:-}"
INPUT_DIR="${EXACT_RUNG5_INPUT_DIR:?set EXACT_RUNG5_INPUT_DIR to the staged input directory}"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
REPO_ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
BASE_ARTIFACT="$BUILD_ROOT/probes/nothing-4a-pro/$BASE_LABEL"
BASE_ROOT="$BUILD_ROOT/initramfs/nothing-$BASE_LABEL/root"
BASE_KERNEL_OUT="$BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-$BASE_LABEL"
NEW_ROOT="$BUILD_ROOT/initramfs/nothing-$OUTPUT_LABEL/root"
OUTPUT_DIR="$BUILD_ROOT/probes/nothing-4a-pro/$OUTPUT_LABEL"
KERNEL_BASE="$BUILD_ROOT/kernel/android-common-6.6-2025-07_r10"
STOCK_BOOT="${STOCK_BOOT:-$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img}"
TRUSTED_KEY="$BUILD_ROOT/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem"
CLANG_DIR="$BUILD_ROOT/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928"
PAYLOAD="$REPO_ROOT/$PAYLOAD_RELATIVE"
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

    [ -n "$expected" ] || die "PIN-BUMP REQUIRED: record the reviewed SHA-256 for $path"
    require_file "$path"
    actual="$(sha256sum "$path" | awk '{ print $1 }')"
    [ "$actual" = "$expected" ] ||
        die "SHA-256 mismatch for $path: expected $expected, got $actual"
}

require_static_aarch64_elf() {
    local path="$1"

    require_file "$path"
    readelf -h "$path" | grep -Eq 'Machine:[[:space:]]+AArch64$' ||
        die "staged executable is not AArch64: $path"
    if readelf -l "$path" | grep -q 'Requesting program interpreter'; then
        die "staged executable is dynamically linked: $path"
    fi
}

command -v jq >/dev/null 2>&1 || die "jq is required"
command -v readelf >/dev/null 2>&1 || die "readelf is required"
case "$EXPOSE_INIT_MODE" in
    poll|entry-dwell) ;;
    *) die "EXPOSE_INIT_MODE must be poll or entry-dwell" ;;
esac
case "$EXPOSE_RAMOOPS_CMDLINE" in
    0|1) ;;
    *) die "EXPOSE_RAMOOPS_CMDLINE must be 0 or 1" ;;
esac
case "$EXPOSE_STAGE0_DWELL_SECONDS_VALUE" in
    ''|*[!0-9]*) die "EXPOSE_STAGE0_DWELL_SECONDS_VALUE must be an integer" ;;
esac
[ "$EXPOSE_STAGE0_DWELL_SECONDS_VALUE" -ge 1 ] &&
    [ "$EXPOSE_STAGE0_DWELL_SECONDS_VALUE" -le 900 ] ||
    die "EXPOSE_STAGE0_DWELL_SECONDS_VALUE must be from 1 through 900"
if [ -n "$EXPOSE_INIT_SOURCE_PATCH" ] || [ -n "$EXPOSE_INIT_SOURCE_PATCH_SHA256" ]; then
    [ -n "$EXPOSE_INIT_SOURCE_PATCH" ] && [ -n "$EXPOSE_INIT_SOURCE_PATCH_SHA256" ] ||
        die "EXPOSE_INIT_SOURCE_PATCH and its SHA-256 pin must be set together"
    command -v patch >/dev/null 2>&1 || die "patch is required for the selected init-source delta"
    require_sha256 "$EXPOSE_INIT_SOURCE_PATCH" "$EXPOSE_INIT_SOURCE_PATCH_SHA256"
fi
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
[ -z "$STOCK_BOOT_SHA256" ] || require_sha256 "$STOCK_BOOT" "$STOCK_BOOT_SHA256"
require_sha256 "$PAYLOAD" "$PAYLOAD_SHA256"
require_sha256 "$TOUCH_LIST" "$TOUCH_LIST_SHA256"
require_sha256 "$INPUT_DIR/expose-exact-native-host-gate" "$EXACT_HOST_SHA256"
require_sha256 "$INPUT_DIR/expose-tool" "$EXPOSE_TOOL_SHA256"
# @ref LLP 0157#6-fling-physics — the attended phone path must be executable
# by the target itself; a host-native gate cannot earn physical evidence.
require_static_aarch64_elf "$INPUT_DIR/expose-exact-native-host-gate"
require_static_aarch64_elf "$INPUT_DIR/expose-tool"
require_sha256 "$INPUT_DIR/touchpanel_event_notify.ko" "$TOUCH_NOTIFY_SHA256"
require_sha256 "$INPUT_DIR/spi-msm-geni.ko" "$TOUCH_SPI_SHA256"
require_sha256 "$INPUT_DIR/ft3683g.ko" "$TOUCH_FT3683G_SHA256"
require_file "$INPUT_DIR/exact.commit"
[ "$(tr -d '\r\n' <"$INPUT_DIR/exact.commit")" = "$EXACT_COMMIT" ] ||
    die "staged Exact host does not match the pinned Exact commit"

# A lane may raise the old adjacent-build claim ceiling only by proving every
# inherited and touch module byte-identical to its installed stock archive.
# @ref LLP 0157#6-fling-physics — N-BLACK requires per-module 2603231635 provenance.
if [ -n "$STOCK_MODULE_DIR" ]; then
    [ -d "$STOCK_MODULE_DIR" ] || die "missing stock module directory: $STOCK_MODULE_DIR"
    stock_module_manifest="$INPUT_DIR/stock-module-provenance.sha256"
    stock_module_replacements="$INPUT_DIR/stock-module-replacements.txt"
    : >"$stock_module_manifest"
    : >"$stock_module_replacements"
    checked_modules=0
    while IFS= read -r module; do
        module_name="$(basename "$module")"
        stock_module="$STOCK_MODULE_DIR/$module_name"
        require_file "$stock_module"
        if ! cmp -s "$module" "$stock_module"; then
            [ "$REPLACE_CHANGED_STOCK_MODULES" = 1 ] ||
                die "module differs from installed-build stock archive: $module_name"
            printf '%s\n' "$module_name" >>"$stock_module_replacements"
        fi
        printf '%s  inherited/%s\n' "$(sha256sum "$stock_module" | awk '{ print $1 }')" \
            "$module_name" >>"$stock_module_manifest"
        checked_modules=$((checked_modules + 1))
    done < <(find "$BASE_ROOT/lib/modules" -type f -name '*.ko' | sort)
    [ "$checked_modules" -eq 171 ] ||
        die "expected 171 inherited stock modules, checked $checked_modules"
    for module_name in touchpanel_event_notify.ko spi-msm-geni.ko ft3683g.ko; do
        cmp -s "$INPUT_DIR/$module_name" "$STOCK_MODULE_DIR/$module_name" ||
            die "touch module differs from installed-build stock archive: $module_name"
        printf '%s  touch/%s\n' "$(sha256sum "$INPUT_DIR/$module_name" | awk '{ print $1 }')" \
            "$module_name" >>"$stock_module_manifest"
    done
    [ "$(wc -l <"$stock_module_manifest")" -eq 174 ] ||
        die "stock provenance manifest must contain 174 module identities"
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

# Some installed releases change a small subset of the inherited vendor
# ramdisk modules without changing the kernel ABI. A lane that opts in replaces
# those bytes from its exact stock archive before packing the new initramfs.
# @ref LLP 0137#stock-kmi-contract — module provenance is resolved against the
# installed release rather than inherited mechanically from an adjacent build.
if [ -n "$STOCK_MODULE_DIR" ] && [ "$REPLACE_CHANGED_STOCK_MODULES" = 1 ]; then
    while IFS= read -r module_name; do
        [ -n "$module_name" ] || continue
        install -m 0644 "$STOCK_MODULE_DIR/$module_name" \
            "$NEW_ROOT/lib/modules/$module_name"
    done <"$stock_module_replacements"
fi

git -C "$REPO_ROOT" show \
    "$BASE_INIT_SOURCE_COMMIT:src/phase0/nothing-builtin-init/expose-init.c" \
    >"$tmp_init_source"
if [ -n "$EXPOSE_INIT_SOURCE_PATCH" ]; then
    patch --silent "$tmp_init_source" <"$EXPOSE_INIT_SOURCE_PATCH"
fi
init_cflags=(
    "-DEXPOSE_INIT_TAG=\"$EXPOSE_INIT_TAG\""
)
if [ "$EXPOSE_INIT_MODE" = entry-dwell ]; then
    # @ref LLP 0114#clear-persistent-no-handoff-autonomous-run — this bounded
    # mode proves replacement PID 1 entry without depending on vendor modules.
    init_cflags+=(
        -DEXPOSE_ENABLE_STAGE0_DWELL=1
        "-DEXPOSE_STAGE0_DWELL_SECONDS=$EXPOSE_STAGE0_DWELL_SECONDS_VALUE"
        -DEXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER=1
        -DEXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE=1
        -DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1
    )
else
    init_cflags+=(
        -DEXPOSE_ENABLE_STAGE0_POLL_NO_HANDOFF=1
        "-DEXPOSE_STAGE0_DWELL_SECONDS=$EXPOSE_STAGE0_DWELL_SECONDS_VALUE"
        -DEXPOSE_ENABLE_STAGE0_EXIT_BOOTLOADER=1
        -DEXPOSE_ENABLE_STAGE0_DURABLE_EVIDENCE=1
        -DEXPOSE_ENABLE_STAGE0_PMSG_EVIDENCE=1
        -DEXPOSE_ENABLE_STAGE0_EXPLICIT_DEV=1
        -DEXPOSE_ENABLE_STAGE0_LOAD_VENDOR_MODULES=1
        -DEXPOSE_MODULE_LOAD_PASSES=1
        '-DEXPOSE_EXTRA_MODULE_BASE_DIR="/expose-extra-modules"'
        -DEXPOSE_ENABLE_STAGE0_STORAGE_PROBE=1
        -DEXPOSE_ENABLE_STAGE0_CONTROL_PLANE=1
        -DEXPOSE_STAGE0_CONTROL_SECONDS=420
        -DEXPOSE_STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS=0
        -DEXPOSE_ENABLE_STAGE0_USB_CONTROL=1
        -DEXPOSE_ENABLE_STAGE0_USB_CONTROL_BIND=1
        -DEXPOSE_ENABLE_STAGE0_USB_ROLE_FORCE=1
        -DEXPOSE_STAGE0_USB_ROLE_FORCE_INTERVAL_TICKS=5
        -DEXPOSE_ENABLE_STAGE0_USB_DRIVER_DIAG=1
        -DEXPOSE_ENABLE_STAGE0_PRE_KEYBOARD_STATUS=1
        -DEXPOSE_ENABLE_STAGE0_PAYLOAD=1
    )
fi
"$AARCH64_CC" -x c -static -Os -s -Wall -Wextra \
    "${init_cflags[@]}" \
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
module_list_sha256="$(sha256sum "$NEW_ROOT/expose-modules.load" | awk '{ print $1 }')"
[ "$(wc -l <"$NEW_ROOT/expose-modules.load")" -eq 171 ] ||
    die "integrated module closure is not exactly 171 rows"

{
    sha256sum \
        "$BASE_ARTIFACT/boot.img" \
        "$STOCK_BOOT" \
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
        "$INPUT_DIR/exact.commit" \
        "$NEW_ROOT/expose-modules.load"
} >"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
if [ -n "$STOCK_MODULE_DIR" ]; then
    sha256sum "$INPUT_DIR/stock-module-provenance.sha256" \
        >>"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
    sha256sum "$INPUT_DIR/stock-module-replacements.txt" \
        >>"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
fi
if [ -n "$EXPOSE_INIT_SOURCE_PATCH" ]; then
    sha256sum "$EXPOSE_INIT_SOURCE_PATCH" \
        >>"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
fi
{
    echo "source_commit=$BASE_INIT_SOURCE_COMMIT"
    echo "source_sha256=$BASE_INIT_SOURCE_SHA256"
    echo "reproduced_acm163_binary_sha256=$BASE_INIT_BINARY_SHA256"
    echo "integrated_binary_sha256=$EXPOSE_INIT_SHA256"
    echo "exact_branch=$EXACT_BRANCH"
    echo "exact_commit=$EXACT_COMMIT"
    echo "exact_source_worktree=$EXACT_SOURCE_WORKTREE"
    echo "exact_lineage=$EXACT_LINEAGE"
    echo "delta=$INTEGRATION_DELTA"
    echo "installed_build=$INSTALLED_BUILD"
    echo "module_archive_build=$MODULE_ARCHIVE_BUILD"
    echo "archive_installed_build_relation=$ARCHIVE_INSTALLED_BUILD_RELATION"
    echo "stock_boot=$STOCK_BOOT"
    echo "stock_boot_sha256=$(sha256sum "$STOCK_BOOT" | awk '{ print $1 }')"
    echo "init_mode=$EXPOSE_INIT_MODE"
    echo "stage0_dwell_seconds=$EXPOSE_STAGE0_DWELL_SECONDS_VALUE"
    echo "explicit_ramoops_cmdline=$EXPOSE_RAMOOPS_CMDLINE"
    if [ -n "$EXPOSE_INIT_SOURCE_PATCH" ]; then
        echo "init_source_patch=$EXPOSE_INIT_SOURCE_PATCH"
        echo "init_source_patch_sha256=$EXPOSE_INIT_SOURCE_PATCH_SHA256"
    fi
    if [ -n "$STOCK_MODULE_DIR" ]; then
        echo "stock_module_dir=$STOCK_MODULE_DIR"
        echo "stock_module_provenance_count=174"
        echo "stock_module_provenance_sha256=$(sha256sum "$INPUT_DIR/stock-module-provenance.sha256" | awk '{ print $1 }')"
        echo "stock_module_replacement_count=$(wc -l <"$INPUT_DIR/stock-module-replacements.txt")"
        echo "stock_module_replacements_sha256=$(sha256sum "$INPUT_DIR/stock-module-replacements.txt" | awk '{ print $1 }')"
    fi
} >"$OUTPUT_DIR/integration-evidence/expose-init-timing-delta.txt"
integration_manifest_sha256="$(
    sha256sum "$OUTPUT_DIR/integration-evidence/integration-inputs.sha256" |
        awk '{ print $1 }'
)"

jq -cn \
    --arg artifact_name "${OUTPUT_LABEL}-noncredit-diagnostic" \
    --arg installed_build "$INSTALLED_BUILD" \
    --arg module_archive_build "$MODULE_ARCHIVE_BUILD" \
    --arg archive_relation "$ARCHIVE_INSTALLED_BUILD_RELATION" \
    --arg manifest_sha256 "$integration_manifest_sha256" \
    --arg module_manifest_sha256 "$module_list_sha256" \
    '{
        archive_installed_build_relation: $archive_relation,
        artifact_name: $artifact_name,
        image_class: "noncredit-diagnostic",
        installed_build: $installed_build,
        llp_0137_item_12_qualified: false,
        llp_0147_developer_pixel_proof: false,
        llp_0151_credit: false,
        manifest_sha256: $manifest_sha256,
        module_archive_build: $module_archive_build,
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
if [ -n "$STOCK_MODULE_DIR" ]; then
    cp "$INPUT_DIR/stock-module-provenance.sha256" \
        "$OUTPUT_DIR/integration-evidence/stock-module-provenance.sha256"
    cp "$INPUT_DIR/stock-module-replacements.txt" \
        "$OUTPUT_DIR/integration-evidence/stock-module-replacements.txt"
fi
if [ -n "$EXPOSE_INIT_SOURCE_PATCH" ]; then
    cp "$EXPOSE_INIT_SOURCE_PATCH" "$OUTPUT_DIR/integration-evidence/"
fi

boot_cmdline_append="rdinit=/expose-init init=/expose-init expose.probe=$OUTPUT_LABEL panic=30"
if [ "$EXPOSE_RAMOOPS_CMDLINE" = 1 ]; then
    boot_cmdline_append="$boot_cmdline_append ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2"
fi

PATH="$BUILD_ROOT/tools/bin:$PATH" \
KERNEL_BASE_DIR="$KERNEL_BASE" \
KERNEL_COMMIT="$BASE_KERNEL_COMMIT" \
KERNEL_CONFIG="$BASE_KERNEL_OUT/.config" \
ABI_SYMLIST="$BASE_KERNEL_OUT/abi_symbollist.raw" \
CLANG_DIR="$CLANG_DIR" \
SYSTEM_TRUSTED_KEYS="$TRUSTED_KEY" \
MODULE_SIGNING_CERTS_STATE_DIR="$MODULE_SIGNING_CERTS_STATE_DIR" \
BUILTIN_INITRAMFS_DIR="$NEW_ROOT" \
BOOT_CMDLINE_APPEND="$boot_cmdline_append" \
DISABLE_MODULE_SIG_PROTECT=1 \
KBUILD_BUILD_USER=kleaf \
KBUILD_BUILD_HOST=expose-d3-sgm-vblank \
KBUILD_BUILD_TIMESTAMP='Sat Aug 16 00:04:49 UTC 2025' \
MAKE_JOBS="${MAKE_JOBS:-48}" \
LABEL="$OUTPUT_LABEL" \
"$REPO_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh" \
    "$STOCK_BOOT" "$OUTPUT_DIR"

sha256sum "$OUTPUT_DIR/boot.img" >"$OUTPUT_DIR/boot.img.sha256"
echo "Built DirectScroll/text image from known-good acm-163 baseline:"
echo "  $OUTPUT_DIR/boot.img"
cat "$OUTPUT_DIR/boot.img.sha256"
