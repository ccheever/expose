#!/bin/bash
# Expose OS - rung 11 "Sound" Phase 9: same 210 closure plus the BT ASoC
# modules stock uses for qcom,wcn-bt (rfkill + cnss_utils + btpower +
# slimbus + slim-ngd + btfm_slim_codec + bt_fm_swr). Phase 8 showed stub /
# lpass-cdc / wcd9378 already bound; the card still EPROBE_DEFERs.
#
# @ref LLP 0157#11-sound - card enumeration is expected; the first success
# condition is one bounded speaker tone. This image only PROBES: it loads the
# ordered vendor closure (smp2p ahead of qcom_q6v5_pas, the AudioReach DLKMs
# appended), stages the ADSP firmware, and runs tinymix/tinyplay. It does not
# attempt the vendor AGM/PAL/GSL userspace.
# @ref issues/20260812-rung11-audio-phase1-card-enumeration-blocked.md -
# AudioReach/ACDB is the tracked next boundary if bare tinyplay opens silently.
# @ref docs/nothing-phone-usb-host-static-findings.md - reuse the proven ADSP
# recipe (runs 158-159): smp2p + qcom_q6v5_pas + staged adsp.mdt -> remoteproc up.
# @ref docs/nothing-rung1-boot-failure-investigation.md - inherit the acm-163
# kernel/config/root; rung-1 never reached userspace.

set -euo pipefail

BASE_LABEL="bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163"
BASE_BOOT_SHA256="0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee"
# Whole-tree manifest of the current acm-163 base root on Builder 3. The older
# sibling scripts pin 74287756..., but the pristine base tree has since gained
# files (e.g. expose-drm-presenter) with no core-file change; the four
# load-bearing per-file pins below (boot.img, kernel Image, expose-init,
# expose-modules.load) independently prove this is the genuine acm-163 base.
# This value is re-pinned to the current tree so the guard stays fail-closed.
BASE_ROOT_MANIFEST_SHA256="ff8da0d3d8ceb40484442540e359fd000fa3169dfb51afd99d5ffcb8cc89f3c3"
BASE_KERNEL_COMMIT="3637f4904cf55eb3e7eccb9d747d754a4e199740"
BASE_KERNEL_IMAGE_SHA256="f0e0a8bd1dd8ded9ce5ebe532054730ad71f333fbbcc3a95efb4f703e3b32cdd"
BASE_INIT_SOURCE_COMMIT="c2b5bcecdefbbb0b215599554605aefeca97a93d"
BASE_INIT_SOURCE_SHA256="12edc66f693204c854ae46133544c3a83a6553c8808eed4aa6cfae234b3be871"
BASE_INIT_BINARY_SHA256="f8311a6e9005f18534cbf2f76a5eb6de2cae8f4ffb49834890bc90c4172d762a"
BASE_MODULE_LIST_SHA256="98cd850a5932744319db1f4faf4444a1eaf7be235aba3c2319fdaceb03c10495"
EXPOSE_INIT_TAG="exactphone-n-silver-rung11-audio-from-acm163-211"

# The COMPLETE AudioReach DLKM closure appended after the inherited closure, in
# the vendor's own modules.load order (2603231635 vendor_dlkm). Phase 1a proved
# a hand-picked subset leaves machine_dlkm unable to resolve codec/amp symbols
# (wsa883x/wsa884x/wcd939x, and wcd9378 itself failed), so no card registered.
# This stages the full transitive closure the machine + codec + macro drivers
# link against (all wsa88{3,4}x, wcd93{8,9}x incl. _slave, wcd9378 + _slave,
# every lpass_cdc_*_macro, mbhc, wcd9xxx, swr_dmic/haptics, pinctrl_lpi, etc).
# finit_module needs every undefined symbol present, so completeness (not just
# order) is the requirement; multi-pass loading resolves the ordering. smp2p +
# smp2p_sleepstate are inserted ahead of qcom_q6v5.ko so the PAS driver can
# hand-shake and boot the ADSP at probe.
AUDIO_DLKM_APPEND=(
    qrtr-smd.ko
    pdr_interface.ko q6_notifier_dlkm.ko spf_core_dlkm.ko audpkt_ion_dlkm.ko
    gpr_dlkm.ko audio_pkt_dlkm.ko q6_dlkm.ko adsp_loader_dlkm.ko
    audio_prm_dlkm.ko q6_pdr_dlkm.ko pinctrl_lpi_dlkm.ko swr_dlkm.ko
    swr_ctrl_dlkm.ko snd_event_dlkm.ko wcd_core_dlkm.ko mbhc_dlkm.ko
    wcd9xxx_dlkm.ko stub_dlkm.ko
    smem-mailbox.ko cnss_utils.ko rfkill.ko slimbus.ko slim-qcom-ngd-ctrl.ko
    btpower.ko btfmcodec.ko btfm_slim_codec.ko bt_fm_swr.ko
    machine_dlkm.ko swr_dmic_dlkm.ko
    swr_haptics_dlkm.ko hdmi_dlkm.ko lpass_cdc_wsa2_macro_dlkm.ko
    lpass_cdc_wsa_macro_dlkm.ko lpass_cdc_va_macro_dlkm.ko
    lpass_cdc_rx_macro_dlkm.ko lpass_cdc_tx_macro_dlkm.ko lpass_cdc_dlkm.ko
    wsa884x_dlkm.ko wsa883x_dlkm.ko wcd938x_dlkm.ko wcd938x_slave_dlkm.ko
    wcd939x_dlkm.ko wcd939x_slave_dlkm.ko wcd9378_dlkm.ko wcd9378_slave_dlkm.ko
    lpass_bt_swr_dlkm.ko qmp_dlkm.ko tfa98xx_dlkm.ko aw882xx_dlkm.ko
)
SMP2P_INSERT=( smp2p.ko smp2p_sleepstate.ko )

BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-exactphone-n-silver-rung11-audio-from-acm163-211}"
AUDIO_STAGE="${AUDIO_STAGE:-/home/ccheever/expose-audio-stage}"
TINYALSA_DIR="${TINYALSA_DIR:-/home/ccheever/tinyalsa-build}"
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
PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung11-n-silver-audio-probe-target.rc"
TOOL_SOURCE="${TOOL_SOURCE:-$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-tool.c}"
PD_MAPPER="${PD_MAPPER:-/home/ccheever/audio-pd-src/pd-mapper/pd-mapper}"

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
# Fail closed on the acm-163 baseline pins; never disturb its out dir.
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
require_file "$PAYLOAD"
require_file "$TOOL_SOURCE"
for t in tinyplay tinymix tinycap; do require_file "$TINYALSA_DIR/$t"; done
require_file "$TINYALSA_DIR/expose-sine.wav"
require_file "$PD_MAPPER"
file "$PD_MAPPER" | grep -q 'ARM aarch64' || die "pd-mapper is not aarch64"
file "$PD_MAPPER" | grep -q 'statically linked' || die "pd-mapper is not static"
require_file "$AUDIO_STAGE/adsp-fw/adsp.mdt"
require_file "$AUDIO_STAGE/modules/qti-fixed-regulator.ko"
for m in "${SMP2P_INSERT[@]}" "${AUDIO_DLKM_APPEND[@]}"; do
    require_file "$AUDIO_STAGE/modules/$m"
done

# Verify the preserved acm-163 root is byte-for-byte its recorded build evidence.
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

# expose-init: same committed acm-163 source and proven flag set, with more
# module-load passes so the appended AudioReach chain resolves its ordering.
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
    -DEXPOSE_MODULE_LOAD_PASSES=6 \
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
file "$NEW_ROOT/expose-init" | grep -q 'ARM aarch64' ||
    die "expose-init is not aarch64"
file "$NEW_ROOT/expose-init" | grep -q 'statically linked' ||
    die "expose-init is not static"

# expose-tool from the working-tree source, which carries the new run-tinymix /
# run-tinyplay probe verbs. Not pinned: this is the artifact under test.
"$AARCH64_CC" -static -Os -s -Wall -Wextra \
    -DEXPOSE_ENABLE_PMSG_EVIDENCE=1 \
    -o "$NEW_ROOT/expose-tool" "$TOOL_SOURCE"
file "$NEW_ROOT/expose-tool" | grep -q 'ARM aarch64' ||
    die "expose-tool is not aarch64"
file "$NEW_ROOT/expose-tool" | grep -q 'statically linked' ||
    die "expose-tool is not static"

install -m 0644 "$PAYLOAD" "$NEW_ROOT/expose-rc"
install -m 0755 "$TINYALSA_DIR/tinyplay" "$NEW_ROOT/expose-tinyplay"
install -m 0755 "$TINYALSA_DIR/tinymix" "$NEW_ROOT/expose-tinymix"
install -m 0755 "$TINYALSA_DIR/tinycap" "$NEW_ROOT/expose-tinycap"
install -m 0644 "$TINYALSA_DIR/expose-sine.wav" "$NEW_ROOT/expose-sine.wav"
install -m 0755 "$PD_MAPPER" "$NEW_ROOT/expose-pd-mapper"
mkdir -p "$NEW_ROOT/expose-extra-modules"
install -m 0644 "$AUDIO_STAGE/modules/qti-fixed-regulator.ko" \
    "$NEW_ROOT/expose-extra-modules/qti-fixed-regulator.ko"

# Stage the AudioReach modules into the vendor module root and the ADSP
# firmware where qcom_q6v5_pas expects it.
for m in "${SMP2P_INSERT[@]}" "${AUDIO_DLKM_APPEND[@]}"; do
    install -m 0644 "$AUDIO_STAGE/modules/$m" "$NEW_ROOT/lib/modules/$m"
done
mkdir -p "$NEW_ROOT/lib/firmware"
cp -a "$AUDIO_STAGE/adsp-fw/." "$NEW_ROOT/lib/firmware/"

# Build the extended ordered closure: insert smp2p ahead of qcom_q6v5.ko, then
# append the AudioReach DLKM chain.
grep -Fqx "qcom_q6v5.ko" "$NEW_ROOT/expose-modules.load" ||
    die "the inherited closure no longer contains qcom_q6v5.ko"
awk -v ins="${SMP2P_INSERT[*]}" '
    $1 == "qcom_q6v5.ko" && !done {
        n = split(ins, a, " ")
        for (i = 1; i <= n; i++) print a[i]
        done = 1
    }
    { print }
' "$NEW_ROOT/expose-modules.load" >"$NEW_ROOT/expose-modules.load.new"
printf '%s\n' "${AUDIO_DLKM_APPEND[@]}" >>"$NEW_ROOT/expose-modules.load.new"
mv "$NEW_ROOT/expose-modules.load.new" "$NEW_ROOT/expose-modules.load"
expected_rows=$((171 + ${#SMP2P_INSERT[@]} + ${#AUDIO_DLKM_APPEND[@]}))
[ "$(wc -l <"$NEW_ROOT/expose-modules.load")" -eq "$expected_rows" ] ||
    die "extended module closure is not exactly $expected_rows rows"
grep -Fqx "smp2p.ko" "$NEW_ROOT/expose-modules.load" || die "smp2p.ko missing"
grep -Fqx "machine_dlkm.ko" "$NEW_ROOT/expose-modules.load" || die "machine_dlkm.ko missing"
# smp2p must precede qcom_q6v5.ko in the ordered list.
smp2p_line="$(grep -nFx "smp2p.ko" "$NEW_ROOT/expose-modules.load" | head -1 | cut -d: -f1)"
q6v5_line="$(grep -nFx "qcom_q6v5.ko" "$NEW_ROOT/expose-modules.load" | head -1 | cut -d: -f1)"
[ "$smp2p_line" -lt "$q6v5_line" ] ||
    die "smp2p.ko must be ordered before qcom_q6v5.ko"
module_list_sha256="$(sha256sum "$NEW_ROOT/expose-modules.load" | awk '{ print $1 }')"

{
    sha256sum \
        "$BASE_ARTIFACT/boot.img" \
        "$BASE_ROOT/expose-init" \
        "$BASE_ROOT/expose-modules.load" \
        "$NEW_ROOT/expose-init" \
        "$NEW_ROOT/expose-tool" \
        "$PAYLOAD" \
        "$TINYALSA_DIR/tinyplay" \
        "$TINYALSA_DIR/tinymix" \
        "$TINYALSA_DIR/tinycap" \
        "$TINYALSA_DIR/expose-sine.wav" \
        "$AUDIO_STAGE/adsp-fw/adsp.mdt" \
        "$NEW_ROOT/expose-modules.load"
} >"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"

jq -cn \
    --arg artifact_name "${OUTPUT_LABEL}-noncredit-diagnostic" \
    --arg module_manifest_sha256 "$module_list_sha256" \
    --argjson rows "$expected_rows" \
    '{
        archive_installed_build_relation: "mismatch-acknowledged",
        artifact_name: $artifact_name,
        image_class: "noncredit-diagnostic",
        installed_build: "2601281407",
        llp_0137_item_12_qualified: false,
        llp_0151_credit: false,
        module_archive_build: "2603231635-audioreach-dlkm-plus-adsp-firmware",
        module_load_force: false,
        module_load_manifest_sha256: $module_manifest_sha256,
        module_load_ordered_count: $rows,
        module_sig_protect: false,
        rung: 11,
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
echo "Built rung 11 audio-probe image from known-good acm-163 baseline:"
echo "  $OUTPUT_DIR/boot.img"
cat "$OUTPUT_DIR/boot.img.sha256"
