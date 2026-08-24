#!/bin/bash
# Build the N-CLEAR Rung 17 cellular-data + Exact temporary-boot image.
#
# @ref LLP 0157#17-cellular-data — the native QRTR/WDS client creates an
# rmnet_data2 bearer, publishes its lease to a closed sidecar, and retains the
# modem session while three nonce-bound HTTP echoes drive Exact's counter.
# The artifact remains noncredit for LLP 0137/0151 because its diagnostic
# kernel disables module signature protection; that boundary does not weaken
# the Rung 17 cellular-route and changing-pixel discriminator.
# @ref LLP 0126#nothing-phone-fleet — the image is run only by the N-CLEAR
# serial-pinned runner; the build itself contains no device-changing action.

set -euo pipefail
export LC_ALL=C
export PYTHONDONTWRITEBYTECODE=1
# @ref LLP 0157#17b-phone-call — file modes are part of the built-in cpio and
# therefore part of the causal A/B. Do not inherit the invoking shell's umask.
umask 0002

BASE_LABEL="bootimg-exactphone-n-silver-rust-drm-sgm-force-45s-acm-163"
BASE_BOOT_SHA256="0331cc6c5fd7f63917131ab1ea5e77405152ecbb569cd15295b2b947f88477ee"
BASE_KERNEL_COMMIT="3637f4904cf55eb3e7eccb9d747d754a4e199740"
BASE_KERNEL_IMAGE_SHA256="f0e0a8bd1dd8ded9ce5ebe532054730ad71f333fbbcc3a95efb4f703e3b32cdd"
IMS_LINK_LIVENESS_KERNEL_RAW_ICMPV6_SOURCE_SHA256="f792d79c359210913f36838a84bb36b8067830096d37a8e2bbb29c454e7699ce"
IMS_LINK_LIVENESS_KERNEL_ADDRCONF_SOURCE_SHA256="07873f2cab9081e0ffe8368367354432d9162e378cbcb5be2037a252f868bb16"
IMS_LINK_LIVENESS_KERNEL_IPV6_HEADER_SOURCE_SHA256="669cb9519f49760b7f90b27dd18b2e0de00996badeb4f25c0336b83ee96c1737"
BASE_INIT_SOURCE_COMMIT="c2b5bcecdefbbb0b215599554605aefeca97a93d"
BASE_INIT_SOURCE_SHA256="12edc66f693204c854ae46133544c3a83a6553c8808eed4aa6cfae234b3be871"
BASE_INIT_BINARY_SHA256="f8311a6e9005f18534cbf2f76a5eb6de2cae8f4ffb49834890bc90c4172d762a"
BASE_MODULE_LIST_SHA256="98cd850a5932744319db1f4faf4444a1eaf7be235aba3c2319fdaceb03c10495"
EXACT_HOST_SHA256="c438b4848a5f5dde77ac889c6aba2f7d8fed25976d8d189608c58af177fb6931"
QRTR_SOURCE_COMMIT="0428c6541d230cdd253bfa76cef83341e1c2d178"
RMTFS_SOURCE_COMMIT="b30a3eb38f9af283f18dbd3c7755653efc52c094"
PD_MAPPER_SOURCE_COMMIT="5ecd2fe926aca7abfe40724177f63b942cff3947"
TQFTPSERV_SOURCE_COMMIT="b6bb92d40cfffe28621abcf7bfaa6d99beea46cb"
SMP2P_SHA256="cec577c80157a19db07a361ef0a3e852737c4a1bddeadf16d8e2049e4b002aa4"
SMP2P_SLEEPSTATE_SHA256="3ec699c4d0ea515c5c3078af735eb70ab0364114ba549d7e72bb3f17eb69b843"
QRTR_SMD_SHA256="e82ee26171eb44dcf5ca70456fedb9d1ad929510e3c63eeedbce4dc28c83a605"
AGM_CALL_AUDIO_SHA256="6c45e0521c24dfc10efc886a150f1a04de89b829f0f41f34ee076c674072c4da"
OPEN_FASTRPC_AUDIO_SHA256="9508510da0b026576bee90d00fdc0c41dc1afb3b15ceb3ceee68d50f763c94ea"
ACDB_CAL_SHA256="22b69cc9d077bbadba84aa26b0d830dc9bceec7efce63dc0665c062acf848b6b"
ACDB_QWSP_SHA256="151c662e72708c6849e74e526bd915c04fc252d42354affa2fae699b6297516d"
AW882XX_ACF_SHA256="5253997bb34c47d457e69e3d2f8e1766b46af25365c0a26b99532917cafcdc4b"
FASTRPC_KERNEL_MODULE_SHA256="c5a0f2b086831f4dafb820e9d35067251ba448485d03f26985912ccc88ac12a4"
INITRAMFS_MTIME_EPOCH="1755302689"
INITRAMFS_ENTRY_COUNT="207"
INITRAMFS_REGULAR_FILE_COUNT="197"
INITRAMFS_TOPOLOGY_SHA256="9aa09b3b707e71de8bc997c4a09bbf7b32f8f142c8e8c9f20164b5d9496c6127"

IMAGE_NUMBER="${IMAGE_NUMBER:-011}"
EXPOSE_INIT_TAG="nclear-rung17-cellular-mss-qrtr-probe-from-acm163-${IMAGE_NUMBER}"
OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-nclear-rung17-cellular-mss-qrtr-probe-from-acm163-${IMAGE_NUMBER}}"
BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
AARCH64_NM="${AARCH64_NM:-aarch64-linux-gnu-nm}"
HOST_CC="${HOST_CC:-cc}"
REPO_ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
EXACT_HOST="${EXACT_HOST:-$BUILD_ROOT/initramfs/nothing-bootimg-exactphone-n-pink-rung13-wifi-data-from-acm163-021/root/expose-exact-native-host-gate}"
QRTR_SOURCE="${QRTR_SOURCE:-$BUILD_ROOT/rung17-src/qrtr}"
RMTFS_SOURCE="${RMTFS_SOURCE:-$BUILD_ROOT/rung17-src/rmtfs}"
PD_MAPPER_SOURCE="${PD_MAPPER_SOURCE:-$BUILD_ROOT/rung17-src/pd-mapper}"
TQFTPSERV_SOURCE="${TQFTPSERV_SOURCE:-$BUILD_ROOT/rung17-src/tqftpserv}"
RMTFS_PATCH="$REPO_ROOT/scripts/rmtfs-n-clear-direct-uio.patch"
PD_MAPPER_PATCH="$REPO_ROOT/scripts/pd-mapper-uncompressed-jsn.patch"
SSR_BRIDGE_PATCH="$REPO_ROOT/scripts/kernel-patches/n-clear-rung17-qcom-ssr-bridge.patch"
QMI_TRACE_PATCH="${QMI_TRACE_PATCH:-}"
RUNG17B_PUBLIC_TEST_DIAL="${RUNG17B_PUBLIC_TEST_DIAL:-}"
RUNG17B_TARGET_MANIFEST="${RUNG17B_TARGET_MANIFEST:-}"
RUNG17B_IMS_DIAGNOSTIC="${RUNG17B_IMS_DIAGNOSTIC:-}"
RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS="${RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS:-}"
RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS="${RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS:-}"
RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED="${RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED:-}"
RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS="${RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS:-}"
RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY="${RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY:-}"
RUNG17B_IMSS_REGISTRATION_ENABLE_ARM_ENV="${RUNG17B_IMSS_REGISTRATION_ENABLE_ARM:-}"
# @ref LLP 0157#17b-phone-call — discovery arm that additionally hosts the
# AP-side IMS DCM service (770) the modem IMS stack calls to activate its PDP.
RUNG17B_IMS_DCM_DISCOVERY="${RUNG17B_IMS_DCM_DISCOVERY:-}"
# Discovery dial: the DCM discovery arm plus the live-ACM attended dial path.
# The peer number is compile-time only and must be a reviewed, consenting,
# non-emergency E.164 number; it is never a public/emergency/service code.
RUNG17B_IMS_DCM_DISCOVERY_CALL="${RUNG17B_IMS_DCM_DISCOVERY_CALL:-}"
RUNG17B_DISCOVERY_DIAL_NUMBER="${RUNG17B_DISCOVERY_DIAL_NUMBER:-}"
# Stage 2 adds the already-built open AGM/FastRPC audio closure to the proven
# T-Mobile discovery-call image. It is an explicit noncredit diagnostic arm.
RUNG17B_STAGE2_CALL_AUDIO="${RUNG17B_STAGE2_CALL_AUDIO:-}"
# Discovery SMS: native MO SMS to a reviewed consenting peer. The full
# GSM SMS-SUBMIT PDU (which contains the destination) is compiled in.
RUNG17B_DISCOVERY_SMS="${RUNG17B_DISCOVERY_SMS:-}"
RUNG17B_SMS_PDU_HEX="${RUNG17B_SMS_PDU_HEX:-}"
RUNG17B_IMSS_REGISTRATION_ENABLE_ARM="$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM_ENV"
# @ref LLP 0157#imss-registration-enable-edge — an arm without the explicit
# successor policy remains the closed 172/173 generation; image number alone
# must never reinterpret that historical contract as a successor control.
IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2="target-disconnect-or-clean-state0-v2"
IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3="closed-parser-and-sentinel-v3"
RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_ENV="${RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY:-}"
RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY="$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_ENV"
# V36 retains the repaired quiet PRE, reserve-only NAS tail, reserve/no-send
# liveness package, and close-at-cutoff owner lifetime internally. Historical
# selectors are rejected instead of creating a mixed image.
RUNG17B_DIAGNOSTIC_PRE_STRATEGY="${RUNG17B_DIAGNOSTIC_PRE_STRATEGY:-}"
RUNG17B_DIAGNOSTIC_NAS_STRATEGY_LEGACY="${RUNG17B_DIAGNOSTIC_NAS_STRATEGY:-}"
RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY_LEGACY="${RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY:-}"
RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY="reserve-nas-tail-24"
RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY_LEGACY="${RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY:-}"
RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY="reserve-late-ims-rs-once"
RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY_LEGACY="${RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY:-}"
RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY="close-nas-owner-at-cutoff"
RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY_ENV="${RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY:-}"
RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY="$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY_ENV"
IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION="result1-error26-no-effect-result1-other-nonzero-error-noncanonical-rejected-pair-values-validated-dropped-no-raw-v1"
RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION_ENV="${RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION:-}"
RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION="$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION_ENV"
# A nonempty inherited final selector is itself invalid; it must never
# silently select or label v18's common final RX-only window.
RUNG17B_DIAGNOSTIC_FINAL_OBSERVATION_STRATEGY="${RUNG17B_DIAGNOSTIC_FINAL_OBSERVATION_STRATEGY:-}"
MODULE_SIGNING_CERTS_STATE_DIR="${MODULE_SIGNING_CERTS_STATE_DIR:-}"
N_CLEAR_SERIAL="00339362A001843"
N_CLEAR_PRODUCT="FroggerPro"
N_CLEAR_MODEL="A069P"
N_CLEAR_BUILD="2601281407"
N_CLEAR_SLOT="_a"
N_CLEAR_FINGERPRINT="Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys"
SMP2P_STAGE="${SMP2P_STAGE:-$BUILD_ROOT/rung17-stage/modules}"
BASE_ARTIFACT="$BUILD_ROOT/probes/nothing-4a-pro/$BASE_LABEL"
BASE_ROOT="$BUILD_ROOT/initramfs/nothing-$BASE_LABEL/root"
BASE_KERNEL_OUT="$BUILD_ROOT/kernel/out/android-common-6.6-2025-07_r10-$BASE_LABEL"
NEW_ROOT="$BUILD_ROOT/initramfs/nothing-$OUTPUT_LABEL/root"
OUTPUT_DIR="$BUILD_ROOT/probes/nothing-4a-pro/$OUTPUT_LABEL"
KERNEL_BASE="$BUILD_ROOT/kernel/android-common-6.6-2025-07_r10"
STOCK_BOOT="$BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img"
TRUSTED_KEY="$BUILD_ROOT/firmware/nothing-4a-pro/module-signing-certs/from-stock-kernel/cert-00-020a9b00.pem"
CLANG_DIR="$BUILD_ROOT/prebuilts/clang/host/linux-x86/clang-prebuilts-11368308/clang-r510928"
CELLULAR_PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung17-n-clear-cellular-probe-target.rc"
IMS_DIAGNOSTIC_PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung17b-n-clear-ims-diagnostic-target.rc"
PAYLOAD="$CELLULAR_PAYLOAD"
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    PAYLOAD="$IMS_DIAGNOSTIC_PAYLOAD"
fi
TOOL_SOURCE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-tool.c"
SND_SPEAKER_CONTROLS="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/snd-speaker-controls.h"
SND_AGMPLAY="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/snd-agmplay.h"
SND_AGM_DEVNODES="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/snd-agm-devnodes.h"
QMI_CELLULAR_SOURCE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-qmi-cellular.c"
QMI_PDC_WIRE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-qmi-pdc-wire.h"
QMI_IMSS_WIRE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-qmi-imss-wire.h"
QMI_VOICE_WIRE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-qmi-voice-wire.h"
QMI_WDS_WIRE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-qmi-wds-wire.h"
RUNG17B_DATA_WIRE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung17b-data-wire.h"
RUNG17B_PEER_WIRE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung17b-peer-wire.h"
RUNG17B_TARGET_RUNTIME="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung17b-target-runtime.h"
RUNG17B_TARGET_GENERATOR="$REPO_ROOT/tools/rung17b/generate_target.py"
KERNEL_BUILD_SCRIPT="$REPO_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh"
STAGE0_COMMANDS="$REPO_ROOT/tools/stage0-check/commands.json"
STAGE0_VALIDATE="$REPO_ROOT/tools/stage0-check/validate.py"
STAGE0_CDISPATCH="$REPO_ROOT/tools/stage0-check/cdispatch.py"
STAGE0_GEN_REGISTRY="$REPO_ROOT/tools/stage0-check/gen_registry.py"
STAGE0_LIFECYCLE_TEST="$REPO_ROOT/tools/rung17b/test_stage0_child_lifecycle.c"
QMI_PDC_WIRE_TEST="$REPO_ROOT/tools/rung17b/test_qmi_pdc_wire.c"
QMI_IMSS_WIRE_TEST="$REPO_ROOT/tools/rung17b/test_qmi_imss_wire.c"
QMI_WDS_WIRE_TEST="$REPO_ROOT/tools/rung17b/test_qmi_wds_wire.c"
FETCH_SOURCE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung13-fetch-input.c"
EXACT_MODULE_MANIFEST="$REPO_ROOT/docs/d6-fleet/manifests/20260806-n-silver-2601281407-vendor_dlkm-modules-sha256.txt"
AUDIO_STAGE="${AUDIO_STAGE:-$HOME/expose-audio-stage}"
STAGE2_AUDIO_BINARIES="${STAGE2_AUDIO_BINARIES:-$BUILD_ROOT/stage2-audio-binaries}"
VENDOR_OTA_ROOT="${VENDOR_OTA_ROOT:-$BUILD_ROOT/firmware/nothing-4a-pro/ota-extract/FroggerPro_B4.1-260323-1635/vendor-erofs-mount}"
ACDB_SOURCE_DIR="$VENDOR_OTA_ROOT/etc/acdbdata/kera_qrd"
AW882XX_ACF_SOURCE="$VENDOR_OTA_ROOT/firmware/aw882xx_acf.bin"
FASTRPC_KERNEL_MODULE_SOURCE="${FASTRPC_KERNEL_MODULE_SOURCE:-$BUILD_ROOT/inputs/npink-260323-vendor-dlkm/frpc-adsprpc.ko}"
AUDIO_DLKM_APPEND=(
    qrtr-smd.ko
    pdr_interface.ko q6_notifier_dlkm.ko spf_core_dlkm.ko audpkt_ion_dlkm.ko
    gpr_dlkm.ko audio_pkt_dlkm.ko q6_dlkm.ko adsp_loader_dlkm.ko
    audio_prm_dlkm.ko q6_pdr_dlkm.ko pinctrl_lpi_dlkm.ko swr_dlkm.ko
    swr_ctrl_dlkm.ko snd_event_dlkm.ko wcd_core_dlkm.ko mbhc_dlkm.ko
    wcd9xxx_dlkm.ko stub_dlkm.ko
    smem-mailbox.ko cnss_utils.ko rfkill.ko slimbus.ko slim-qcom-ngd-ctrl.ko
    btpower.ko btfmcodec.ko btfm_slim_codec.ko bt_fm_swr.ko
    machine_dlkm.ko swr_dmic_dlkm.ko swr_haptics_dlkm.ko hdmi_dlkm.ko
    lpass_cdc_wsa2_macro_dlkm.ko lpass_cdc_wsa_macro_dlkm.ko
    lpass_cdc_va_macro_dlkm.ko lpass_cdc_rx_macro_dlkm.ko
    lpass_cdc_tx_macro_dlkm.ko lpass_cdc_dlkm.ko wsa884x_dlkm.ko
    wsa883x_dlkm.ko wcd938x_dlkm.ko wcd938x_slave_dlkm.ko
    wcd939x_dlkm.ko wcd939x_slave_dlkm.ko wcd9378_dlkm.ko
    wcd9378_slave_dlkm.ko lpass_bt_swr_dlkm.ko qmp_dlkm.ko
    tfa98xx_dlkm.ko aw882xx_dlkm.ko
)

die() { echo "ERROR: $*" >&2; exit 1; }
require_file() { [ -f "$1" ] || die "missing file: $1"; }
require_sha256() {
    local path="$1" expected="$2" actual
    require_file "$path"
    actual="$(sha256sum "$path" | awk '{ print $1 }')"
    [ "$actual" = "$expected" ] ||
        die "SHA-256 mismatch for $path: expected $expected, got $actual"
}
require_git_blob_sha256() {
    local repo="$1" commit="$2" path="$3" expected="$4" actual
    actual="$(git -C "$repo" show "$commit:$path" | sha256sum | awk '{ print $1 }')"
    [ "$actual" = "$expected" ] ||
        die "SHA-256 mismatch for $commit:$path: expected $expected, got $actual"
}

# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — the second same-owner Start axis has one externally reviewed arm selector.
# @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
# — the fresh producer epoch has one externally reviewed projection selector.
# Require the admitted invocation to spell both exactly once; inherited values
# may only confirm them.
diagnostic_ims_wds_second_start_strategy_argument=""
diagnostic_ims_wds_second_start_strategy_argument_count=0
diagnostic_ims_wds_second_start_rejection_class_projection_argument=""
diagnostic_ims_wds_second_start_rejection_class_projection_argument_count=0
diagnostic_imss_registration_enable_arm_argument=""
diagnostic_imss_registration_enable_arm_argument_count=0
diagnostic_imss_registration_enable_control_policy_argument=""
diagnostic_imss_registration_enable_control_policy_argument_count=0
diagnostic_ims_dcm_discovery_argument_count=0
diagnostic_stage2_call_audio_argument_count=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --ims-dcm-discovery)
            diagnostic_ims_dcm_discovery_argument_count=$((
                diagnostic_ims_dcm_discovery_argument_count + 1
            ))
            [ "$diagnostic_ims_dcm_discovery_argument_count" -eq 1 ] ||
                die "--ims-dcm-discovery must be passed at most once"
            RUNG17B_IMS_DCM_DISCOVERY=1
            shift
            ;;
        --ims-dcm-discovery-sms)
            [ "$#" -ge 2 ] || die "--ims-dcm-discovery-sms requires the SMS-SUBMIT PDU hex"
            diagnostic_ims_dcm_discovery_argument_count=$((
                diagnostic_ims_dcm_discovery_argument_count + 1
            ))
            [ "$diagnostic_ims_dcm_discovery_argument_count" -eq 1 ] ||
                die "--ims-dcm-discovery-sms must be passed at most once"
            RUNG17B_IMS_DCM_DISCOVERY=1
            RUNG17B_IMS_DCM_DISCOVERY_CALL=1
            export RUNG17B_IMS_DCM_DISCOVERY_CALL
            RUNG17B_DISCOVERY_SMS=1
            RUNG17B_DISCOVERY_DIAL_NUMBER="+10000000000"
            RUNG17B_SMS_PDU_HEX="$2"
            shift 2
            ;;
        --ims-dcm-discovery-call)
            [ "$#" -ge 2 ] || die "--ims-dcm-discovery-call requires the E.164 peer number"
            diagnostic_ims_dcm_discovery_argument_count=$((
                diagnostic_ims_dcm_discovery_argument_count + 1
            ))
            [ "$diagnostic_ims_dcm_discovery_argument_count" -eq 1 ] ||
                die "--ims-dcm-discovery-call must be passed at most once"
            RUNG17B_IMS_DCM_DISCOVERY=1
            RUNG17B_IMS_DCM_DISCOVERY_CALL=1
            export RUNG17B_IMS_DCM_DISCOVERY_CALL
            RUNG17B_DISCOVERY_DIAL_NUMBER="$2"
            shift 2
            ;;
        --stage2-call-audio)
            diagnostic_stage2_call_audio_argument_count=$((
                diagnostic_stage2_call_audio_argument_count + 1
            ))
            [ "$diagnostic_stage2_call_audio_argument_count" -eq 1 ] ||
                die "--stage2-call-audio must be passed at most once"
            RUNG17B_STAGE2_CALL_AUDIO=1
            shift
            ;;
        --ims-wds-second-start-strategy)
            [ "$#" -ge 2 ] ||
                die "--ims-wds-second-start-strategy requires a value"
            diagnostic_ims_wds_second_start_strategy_argument_count=$((
                diagnostic_ims_wds_second_start_strategy_argument_count + 1
            ))
            [ "$diagnostic_ims_wds_second_start_strategy_argument_count" -eq 1 ] ||
                die "--ims-wds-second-start-strategy must be passed exactly once"
            diagnostic_ims_wds_second_start_strategy_argument="$2"
            shift 2
            ;;
        --imss-registration-enable-arm)
            [ "$#" -ge 2 ] ||
                die "--imss-registration-enable-arm requires a value"
            diagnostic_imss_registration_enable_arm_argument_count=$((
                diagnostic_imss_registration_enable_arm_argument_count + 1
            ))
            [ "$diagnostic_imss_registration_enable_arm_argument_count" -eq 1 ] ||
                die "--imss-registration-enable-arm must be passed exactly once"
            diagnostic_imss_registration_enable_arm_argument="$2"
            shift 2
            ;;
        --imss-registration-enable-control-policy)
            [ "$#" -ge 2 ] ||
                die "--imss-registration-enable-control-policy requires a value"
            diagnostic_imss_registration_enable_control_policy_argument_count=$((
                diagnostic_imss_registration_enable_control_policy_argument_count + 1
            ))
            [ "$diagnostic_imss_registration_enable_control_policy_argument_count" -eq 1 ] ||
                die "--imss-registration-enable-control-policy must be passed exactly once"
            diagnostic_imss_registration_enable_control_policy_argument="$2"
            shift 2
            ;;
        --ims-wds-second-start-rejection-class-projection)
            [ "$#" -ge 2 ] ||
                die "--ims-wds-second-start-rejection-class-projection requires a value"
            diagnostic_ims_wds_second_start_rejection_class_projection_argument_count=$((
                diagnostic_ims_wds_second_start_rejection_class_projection_argument_count + 1
            ))
            [ "$diagnostic_ims_wds_second_start_rejection_class_projection_argument_count" -eq 1 ] ||
                die "--ims-wds-second-start-rejection-class-projection must be passed exactly once"
            diagnostic_ims_wds_second_start_rejection_class_projection_argument="$2"
            shift 2
            ;;
        --nas-owner-lifetime-strategy)
            die "--nas-owner-lifetime-strategy is a rejected v29 selector"
            ;;
        --ims-link-liveness-strategy)
            die "--ims-link-liveness-strategy is a rejected v26-v28 selector"
            ;;
        --nas-tail-strategy)
            die "--nas-tail-strategy is a rejected v23-v25 selector"
            ;;
        *) die "unknown builder argument: $1" ;;
    esac
done
if [ -n "$RUNG17B_DIAGNOSTIC_NAS_STRATEGY_LEGACY" ]; then
    die "RUNG17B_DIAGNOSTIC_NAS_STRATEGY is a rejected v22 selector"
fi
if [ "$RUNG17B_DISCOVERY_SMS" = "1" ]; then
    case "$RUNG17B_SMS_PDU_HEX" in
        *[!0-9a-fA-F]*|"") die "the discovery SMS PDU must be non-empty hex" ;;
    esac
    [ $(( ${#RUNG17B_SMS_PDU_HEX} % 2 )) -eq 0 ] || die "the discovery SMS PDU hex must have an even length"
    [ "$RUNG17B_DISCOVERY_SMS_AUTHORIZATION" = "attended-non-emergency-consenting-peer" ] ||
        die "RUNG17B_DISCOVERY_SMS_AUTHORIZATION must record the reviewed consenting peer"
    PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung17b-n-clear-ims-dcm-call-discovery-target.rc"
    require_file "$PAYLOAD"
fi
if [ "$RUNG17B_IMS_DCM_DISCOVERY_CALL" = "1" ] && [ "$RUNG17B_DISCOVERY_SMS" != "1" ]; then
    case "$RUNG17B_DISCOVERY_DIAL_NUMBER" in
        +[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]|+[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]*) ;;
        *) die "the discovery dial number must be E.164 (+ and 8-15 digits)" ;;
    esac
    [ "${#RUNG17B_DISCOVERY_DIAL_NUMBER}" -le 16 ] ||
        die "the discovery dial number is too long"
    case "$RUNG17B_DISCOVERY_DIAL_NUMBER" in
        +911*|+112*|+999*|+1911|+1112|+1411|+1611|+1711|+1811|+1911*|+*911)
            die "the discovery dial number must not be an emergency or service code" ;;
    esac
    [ "$RUNG17B_DISCOVERY_DIAL_AUTHORIZATION" = "attended-non-emergency-consenting-peer" ] ||
        die "RUNG17B_DISCOVERY_DIAL_AUTHORIZATION must record the reviewed consenting peer"
    # The discovery dial needs the live-ACM QMI launcher so the attended
    # nonce permit can reach the client; select that recipe only now, after
    # the selector parser has run.
    PAYLOAD="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung17b-n-clear-ims-dcm-call-discovery-target.rc"
    require_file "$PAYLOAD"
fi
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    [ "$RUNG17B_IMS_DCM_DISCOVERY_CALL" = "1" ] &&
        [ "$RUNG17B_DISCOVERY_SMS" != "1" ] ||
        die "--stage2-call-audio requires --ims-dcm-discovery-call"
elif [ -n "$RUNG17B_STAGE2_CALL_AUDIO" ]; then
    die "RUNG17B_STAGE2_CALL_AUDIO must be empty or 1"
fi
if [ -n "$RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY_LEGACY" ]; then
    die "RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY is a rejected v23-v25 selector"
fi
if [ -n "$RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY_LEGACY" ]; then
    die "RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY is a rejected v26-v28 selector"
fi
if [ -n "$RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY_LEGACY" ]; then
    die "RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY is a rejected v29 selector"
fi
if [ -n "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY_ENV" ] &&
        [ "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY_ENV" != "$diagnostic_ims_wds_second_start_strategy_argument" ]; then
    die "--ims-wds-second-start-strategy conflicts with the inherited selector"
fi
if [ "$diagnostic_ims_wds_second_start_strategy_argument_count" -eq 1 ]; then
    case "$diagnostic_ims_wds_second_start_strategy_argument" in
        reserve-second-same-owner-ims-wds-start|send-second-same-owner-ims-wds-start-once) ;;
        *) die "--ims-wds-second-start-strategy is invalid" ;;
    esac
    RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY="$diagnostic_ims_wds_second_start_strategy_argument"
fi
if [ -n "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION_ENV" ] &&
        [ "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION_ENV" != "$diagnostic_ims_wds_second_start_rejection_class_projection_argument" ]; then
    die "--ims-wds-second-start-rejection-class-projection conflicts with the inherited selector"
fi
if [ "$diagnostic_ims_wds_second_start_rejection_class_projection_argument_count" -eq 1 ]; then
    [ "$diagnostic_ims_wds_second_start_rejection_class_projection_argument" = "$IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" ] ||
        die "--ims-wds-second-start-rejection-class-projection is invalid"
    RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION="$diagnostic_ims_wds_second_start_rejection_class_projection_argument"
fi
if [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM_ENV" ] &&
        [ "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM_ENV" != "$diagnostic_imss_registration_enable_arm_argument" ]; then
    die "--imss-registration-enable-arm conflicts with the inherited selector"
fi
if [ "$diagnostic_imss_registration_enable_arm_argument_count" -eq 1 ]; then
    case "$diagnostic_imss_registration_enable_arm_argument" in
        reserve|send) ;;
        *) die "--imss-registration-enable-arm is invalid" ;;
    esac
    RUNG17B_IMSS_REGISTRATION_ENABLE_ARM="$diagnostic_imss_registration_enable_arm_argument"
fi
if [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_ENV" ] &&
        [ "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_ENV" != "$diagnostic_imss_registration_enable_control_policy_argument" ]; then
    die "--imss-registration-enable-control-policy conflicts with the inherited selector"
fi
if [ "$diagnostic_imss_registration_enable_control_policy_argument_count" -eq 1 ]; then
    case "$diagnostic_imss_registration_enable_control_policy_argument" in
        "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2"|\
        "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3") ;;
        *) die "--imss-registration-enable-control-policy is invalid" ;;
    esac
    RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY="$diagnostic_imss_registration_enable_control_policy_argument"
fi
case "$RUNG17B_IMS_DIAGNOSTIC" in
    1)
        if [ "$RUNG17B_IMS_DCM_DISCOVERY" = "1" ]; then
            [ "$diagnostic_imss_registration_enable_arm_argument_count" -eq 0 ] &&
                [ -z "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM_ENV" ] &&
                [ "$diagnostic_imss_registration_enable_control_policy_argument_count" -eq 0 ] &&
                [ "$diagnostic_ims_wds_second_start_strategy_argument_count" -eq 0 ] &&
                [ "$diagnostic_ims_wds_second_start_rejection_class_projection_argument_count" -eq 0 ] &&
                [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY_ENV" ] &&
                [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION_ENV" ] ||
                die "the IMS DCM discovery arm rejects the IMSS-edge and v36 selectors"
        elif [ "$diagnostic_imss_registration_enable_arm_argument_count" -eq 1 ]; then
            [ "$diagnostic_ims_wds_second_start_strategy_argument_count" -eq 0 ] &&
                [ "$diagnostic_ims_wds_second_start_rejection_class_projection_argument_count" -eq 0 ] &&
                [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY_ENV" ] &&
                [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION_ENV" ] ||
                die "the IMSS enable edge rejects historical second-Start selectors"
            if [ "$diagnostic_imss_registration_enable_control_policy_argument_count" -eq 0 ]; then
                [ -z "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_ENV" ] ||
                    die "the historical IMSS enable edge rejects an inherited v2 control policy"
            fi
        else
            [ "$diagnostic_imss_registration_enable_control_policy_argument_count" -eq 0 ] &&
                [ -z "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_ENV" ] ||
                die "the IMSS enable control policy requires an explicit arm"
            [ "$diagnostic_ims_wds_second_start_strategy_argument_count" -eq 1 ] ||
                die "the v36 IMS diagnostic requires --ims-wds-second-start-strategy exactly once"
            [ "$diagnostic_ims_wds_second_start_rejection_class_projection_argument_count" -eq 1 ] ||
                die "the v36 IMS diagnostic requires --ims-wds-second-start-rejection-class-projection exactly once"
            [ -z "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM_ENV" ] ||
                die "the v36 IMS diagnostic rejects an inherited IMSS enable arm"
        fi
        ;;
    "")
        [ "$RUNG17B_IMS_DCM_DISCOVERY" != "1" ] ||
            die "--ims-dcm-discovery is valid only in IMS diagnostic mode"
        [ "$diagnostic_ims_wds_second_start_strategy_argument_count" -eq 0 ] &&
            [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY_ENV" ] &&
            [ "$diagnostic_ims_wds_second_start_rejection_class_projection_argument_count" -eq 0 ] &&
            [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION_ENV" ] ||
            die "IMS WDS second-Start selectors are valid only in IMS diagnostic mode"
        [ "$diagnostic_imss_registration_enable_arm_argument_count" -eq 0 ] &&
            [ -z "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM_ENV" ] ||
            die "the IMSS registration-enable selector is valid only in IMS diagnostic mode"
        [ "$diagnostic_imss_registration_enable_control_policy_argument_count" -eq 0 ] &&
            [ -z "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_ENV" ] ||
            die "the IMSS registration-enable control policy is valid only in IMS diagnostic mode"
        ;;
    *) die "RUNG17B_IMS_DIAGNOSTIC must be empty or 1" ;;
esac

# Historical capsules retain their generation-matched runners at the exact
# frozen source revisions.  Rebuilding them from current source would pair a
# v1/v2 identity with the v3-only runner, so refuse before checking tools or
# creating any build output.
# @ref LLP 0157#imss-registration-enable-edge — consumed and sealed arms are
# immutable; a new parser contract requires the explicit 176/177 selector.
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ] &&
        [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" ]; then
    case "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY" in
        "")
            die "images 172/173 are historical; use frozen source commit 513ee9d30ce309aa8033f6f6fdebf2348c830cd4"
            ;;
        "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2")
            die "images 174/175 are historical; use frozen source commit e22aaa554479ef9cb22f202e59d2486419a3e043"
            ;;
        "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3") ;;
        *) die "the IMSS registration-enable control policy is invalid" ;;
    esac
fi

command -v jq >/dev/null 2>&1 || die "jq is required"
command -v patch >/dev/null 2>&1 || die "patch is required"
command -v "$AARCH64_CC" >/dev/null 2>&1 || die "$AARCH64_CC is required"
command -v "$HOST_CC" >/dev/null 2>&1 || die "$HOST_CC is required"
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    command -v "$AARCH64_NM" >/dev/null 2>&1 || die "$AARCH64_NM is required"
fi
[ -z "$RUNG17B_IMS_DIAGNOSTIC" ] || [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ] ||
    die "RUNG17B_IMS_DIAGNOSTIC must be empty or 1"
[ -z "$RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS" ] ||
    [ "$RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS" = "1" ] ||
    die "RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS must be empty or 1"
if [ -n "$RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS" ] &&
        [ "$RUNG17B_IMS_DIAGNOSTIC" != "1" ]; then
    die "the WDS policy settings hypothesis is valid only in IMS diagnostic mode"
fi
[ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS" ] ||
    [ "$RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS" = "1" ] ||
    die "RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS must be empty or 1"
if [ -n "$RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS" ] &&
        [ "$RUNG17B_IMS_DIAGNOSTIC" != "1" ]; then
    die "the post-DFS IMS-owner settings hypothesis is valid only in IMS diagnostic mode"
fi
[ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED" ] ||
    [ "$RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED" = "1" ] ||
    die "RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED must be empty or 1"
if [ -n "$RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED" ] &&
        [ "$RUNG17B_IMS_DIAGNOSTIC" != "1" ]; then
    die "the passive IMS-owner connection hypothesis is valid only in IMS diagnostic mode"
fi
[ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS" ] ||
    [ "$RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS" = "1" ] ||
    die "RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS must be empty or 1"
if [ -n "$RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS" ] &&
        [ "$RUNG17B_IMS_DIAGNOSTIC" != "1" ]; then
    die "the sole post-DFS IMS-owner settings hypothesis is valid only in IMS diagnostic mode"
fi
[ -z "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" ] ||
    [ "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" = "1" ] ||
    die "RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY must be empty or 1"
if [ -n "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" ] &&
        [ "$RUNG17B_IMS_DIAGNOSTIC" != "1" ]; then
    die "the WMS transport-registration query is valid only in IMS diagnostic mode"
fi
diagnostic_hypothesis_count=0
[ -z "$RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS" ] ||
    diagnostic_hypothesis_count=$((diagnostic_hypothesis_count + 1))
[ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS" ] ||
    diagnostic_hypothesis_count=$((diagnostic_hypothesis_count + 1))
[ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED" ] ||
    diagnostic_hypothesis_count=$((diagnostic_hypothesis_count + 1))
[ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS" ] ||
    diagnostic_hypothesis_count=$((diagnostic_hypothesis_count + 1))
if [ "$diagnostic_hypothesis_count" -gt 1 ]; then
    die "diagnostic Current Settings hypotheses are mutually exclusive"
fi
# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — quiet PRE, the reserve-only NAS tail, reserve/no-send liveness, and
# close-at-cutoff owner lifetime are fixed; only transaction 8 is selected.
case "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" in
    "") ;;
    *) die "RUNG17B_DIAGNOSTIC_PRE_STRATEGY is invalid" ;;
esac
case "$RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY" in
    reserve-late-ims-rs-once) ;;
    *) die "RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY is invalid" ;;
esac
[ -z "$RUNG17B_DIAGNOSTIC_FINAL_OBSERVATION_STRATEGY" ] ||
    die "the v36 IMS diagnostic rejects the inherited final-observation selector"
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    [ "$RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS" = "1" ] ||
        die "the v36 IMS diagnostic requires the sole post-DFS owner schedule"
    [ -z "$RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS" ] &&
        [ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS" ] &&
        [ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED" ] ||
        die "the v36 IMS diagnostic rejects historical schedule selectors"
    [ -z "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" ] ||
        die "the v36 IMS diagnostic fixes the quiet PRE internally"
    if [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" ]; then
        [ -z "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" ] ||
            die "the IMSS enable edge rejects the WMS readback discriminator"
        [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" ] &&
            [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" ] ||
            die "the IMSS enable edge rejects second-Start state"
        case "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY:$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" in
            :reserve)
                expected_diagnostic_image_number=172
                expected_diagnostic_output_label="bootimg-nclear-rung17b-imss-registration-enable-reserve-no-dial-from-acm163-172"
                ;;
            :send)
                expected_diagnostic_image_number=173
                expected_diagnostic_output_label="bootimg-nclear-rung17b-imss-registration-enable-send-no-dial-from-acm163-173"
                ;;
            "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2":reserve)
                expected_diagnostic_image_number=174
                expected_diagnostic_output_label="bootimg-nclear-rung17b-imss-registration-enable-v2-reserve-no-dial-from-acm163-174"
                ;;
            "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2":send)
                expected_diagnostic_image_number=175
                expected_diagnostic_output_label="bootimg-nclear-rung17b-imss-registration-enable-v2-send-no-dial-from-acm163-175"
                ;;
            "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3":reserve)
                expected_diagnostic_image_number=176
                expected_diagnostic_output_label="bootimg-nclear-rung17b-imss-registration-enable-v3-reserve-no-dial-from-acm163-176"
                ;;
            "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3":send)
                expected_diagnostic_image_number=177
                expected_diagnostic_output_label="bootimg-nclear-rung17b-imss-registration-enable-v3-send-no-dial-from-acm163-177"
                ;;
            *) die "the IMSS registration-enable policy/arm pair is invalid" ;;
        esac
    elif [ "$RUNG17B_IMS_DCM_DISCOVERY" = "1" ]; then
        [ -z "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" ] ||
            die "the IMS DCM discovery arm rejects the WMS readback discriminator"
        if [ "$RUNG17B_DISCOVERY_SMS" = "1" ]; then
            expected_diagnostic_image_number="${RUNG17B_DISCOVERY_CALL_IMAGE_NUMBER:-190}"
            expected_diagnostic_output_label="bootimg-nclear-rung17b-ims-dcm-discovery-sms-from-acm163-$expected_diagnostic_image_number"
        elif [ "$RUNG17B_IMS_DCM_DISCOVERY_CALL" = "1" ]; then
            if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
                expected_diagnostic_image_number="${RUNG17B_DISCOVERY_CALL_IMAGE_NUMBER:-200}"
                expected_diagnostic_output_label="bootimg-nclear-rung17b-ims-dcm-discovery-call-audio-from-acm163-$expected_diagnostic_image_number"
            else
                expected_diagnostic_image_number="${RUNG17B_DISCOVERY_CALL_IMAGE_NUMBER:-181}"
                expected_diagnostic_output_label="bootimg-nclear-rung17b-ims-dcm-discovery-call-from-acm163-$expected_diagnostic_image_number"
            fi
        else
            expected_diagnostic_image_number=180
            expected_diagnostic_output_label="bootimg-nclear-rung17b-ims-dcm-discovery-no-dial-from-acm163-180"
        fi
    else
        case "$RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY" in
            close-nas-owner-at-cutoff) ;;
            *) die "the v36 IMS diagnostic fixes close-at-cutoff owner lifetime" ;;
        esac
        case "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" in
            reserve-second-same-owner-ims-wds-start|send-second-same-owner-ims-wds-start-once) ;;
            *) die "the v36 IMS diagnostic requires an IMS WDS second Start strategy" ;;
        esac
        [ "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" = "$IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" ] ||
            die "the v36 IMS diagnostic requires the closed rejection-class projection"
        if [ "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" = "1" ]; then
            [ "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" = \
                "reserve-second-same-owner-ims-wds-start" ] ||
                die "the WMS discriminator forbids a second IMS WDS Start"
            expected_diagnostic_image_number=171
            expected_diagnostic_output_label="bootimg-nclear-rung17b-ims-bootstrap-wms-transport-query-no-dial-from-acm163-171"
        else
            case "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" in
                reserve-second-same-owner-ims-wds-start)
                    expected_diagnostic_image_number=169
                    expected_diagnostic_output_label="bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-from-acm163-169"
                    ;;
                send-second-same-owner-ims-wds-start-once)
                    expected_diagnostic_image_number=170
                    expected_diagnostic_output_label="bootimg-nclear-rung17b-ims-bootstrap-no-dial-diagnostic-from-acm163-170"
                    ;;
            esac
        fi
    fi
    [ "$IMAGE_NUMBER" = "$expected_diagnostic_image_number" ] ||
        die "the IMS diagnostic image number does not match its experiment"
    [ "$OUTPUT_LABEL" = "$expected_diagnostic_output_label" ] ||
        die "the IMS diagnostic output label does not match its experiment"
    [ -z "$QMI_TRACE_PATCH" ] ||
        die "the v36 IMS diagnostic forbids an unadmitted QMI trace patch"
else
    [ -z "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" ] &&
        [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" ] &&
        [ -z "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION" ] ||
        die "diagnostic strategy selectors are valid only in IMS diagnostic mode"
fi
diagnostic_experiment="ims-owner-quiet-pre-nas-reserve-tail-reserve-late-ims-rs-110s-close-nas-owner-at-cutoff-second-same-owner-ims-wds-start-quiet-final-read-only"
if [ "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" = "1" ]; then
    diagnostic_experiment="post-dfs-wms-transport-registration-query-quiet-pre-no-dial-read-only"
elif [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" ]; then
    case "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY" in
        "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2")
            diagnostic_experiment="imss-registration-enable-idempotent-reassert-$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM-target-disconnect-or-clean-control-no-dial-v2"
            ;;
        "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3")
            diagnostic_experiment="imss-registration-enable-idempotent-reassert-$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM-closed-parser-and-sentinel-control-no-dial-v3"
            ;;
        "")
            diagnostic_experiment="imss-registration-enable-idempotent-reassert-$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM-positive-imsa-no-dial"
            ;;
        *) die "the IMSS registration-enable control policy is invalid" ;;
    esac
fi
diagnostic_ims_link_liveness_packets_reserved=1
diagnostic_ims_link_liveness_packets_sent=0
diagnostic_ims_link_liveness_send_successes=0
diagnostic_nas_owner_lifetime_close_at_cutoff_strategy=1
diagnostic_nas_owner_lifetime_retain_through_continuity_strategy=0
diagnostic_nas_owner_lifetime_owner_closed_at_cutoff=1
diagnostic_nas_owner_lifetime_owner_retained_at_cutoff=0
diagnostic_nas_owner_lifetime_owner_released_after_continuity=0
diagnostic_ims_wds_second_start_reserve_strategy=0
diagnostic_ims_wds_second_start_send_strategy=0
diagnostic_ims_wds_second_start_transactions_reserved=0
diagnostic_ims_wds_second_start_requests_sent=0
diagnostic_ims_wds_second_start_response_successes=0
diagnostic_ims_wds_second_start_accepted=0
diagnostic_runner_success_summary_field_count=132
if [ "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" = "1" ]; then
    diagnostic_runner_success_summary_field_count=133
fi
case "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" in
    reserve-second-same-owner-ims-wds-start)
        diagnostic_ims_wds_second_start_reserve_strategy=1
        diagnostic_ims_wds_second_start_transactions_reserved=1
        ;;
    send-second-same-owner-ims-wds-start-once)
        diagnostic_ims_wds_second_start_send_strategy=1
        diagnostic_ims_wds_second_start_requests_sent=1
        diagnostic_ims_wds_second_start_response_successes=1
        diagnostic_ims_wds_second_start_accepted=1
        ;;
esac

# @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
# — retain the fixed schedule and second-Start treatment axis.
# @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
# — publish the fresh producer class and receipt identity on one contract.
emit_v36_diagnostic_contract() {
    echo "nas_tail_strategy=$RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY"
    echo "ims_link_liveness_strategy=$RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY"
    echo "nas_owner_lifetime_strategy=$RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY"
    echo "ims_wds_second_start_strategy=$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY"
    if [ "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" = "1" ]; then
        echo "wms_transport_query_strategy=send-empty-once-post-dfs-pre-imsa"
        echo "wms_transport_query_service=5"
        echo "wms_transport_query_message=0x004a"
        echo "wms_transport_query_request_body_bytes=0"
        echo "wms_transport_query_requests_sent=1"
        echo "wms_transport_query_owner_retained_through_observation=1"
    else
        echo "wms_transport_query_strategy=absent"
        echo "wms_transport_query_requests_sent=0"
    fi
    echo "call_action=compile-time-disabled"
    echo "cellular_ui_publication=disabled-diagnostic"
    echo "diagnostic_purpose=ims-bootstrap-runtime-mutation-no-dial"
    echo "dial_literal=invalid-diagnostic-sentinel"
    echo "target=diagnostic-none"
    echo "nas_action_terminal_failure_projection=closed-first-gate-pre-entry-blocker-ims-link-liveness-nas-owner-lifetime-ims-wds-second-start-no-raw-v5"
    echo "nas_action_terminal_failure_causal_behavior_delta=0"
    echo "nas_action_terminal_failure_report_line_delta=1"
    echo "nas_action_terminal_failure_success_report_line_delta=0"
    echo "nas_action_terminal_failure_qmi_wire_delta=0"
    echo "nas_action_terminal_failure_marker_family=nas-auto-register-cellular-done-invalid-v1"
    echo "nas_action_terminal_failure_field_order=cellular-done-invalid-21-field-order-v5"
    echo "nas_action_terminal_failure_field_count=21"
    echo "nas_action_terminal_failure_emission_cardinality=exactly-one-on-projected-failure-otherwise-zero"
    echo "pre_window_entry_blocker_projection=first-blocking-prefix-closed-enum-v1"
    echo "pre_window_entry_blocker_field=pre_window_entry_blocker"
    echo "pre_window_entry_blocker_field_position=after-failed-gate-v1"
    echo "pre_window_entry_blocker_values=not-reached|ims-wds-prefix|dfs-policy-prefix|post-dfs-settings|none"
    echo "pre_window_entry_blocker_priority=ims-wds-prefix-then-dfs-policy-prefix-then-post-dfs-settings-v1"
    echo "pre_window_entry_blocker_report_field_delta=1"
    echo "pre_window_entry_blocker_qmi_wire_delta=0"
    echo "pre_window_entry_blocker_schedule_delta=0"
    echo "pre_window_entry_blocker_owner_lifetime_delta=0"
    echo "pre_window_entry_blocker_raw_retention=none"
    echo "producer_behavior_delta_from_v18=1"
    echo "qmi_tx_schedule_delta_from_v18=1"
    echo "imsa_rx_indication_contract=registration-0x0023-service-0x0024-v1"
    echo "imsa_rx_allowlist_delta_from_v17=query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1"
    echo "imsa_rx_payload_retention=none"
    echo "imsa_rx_unknown_invalid=1"
    echo "imsa_rx_entry_failure_projection=closed-class-count-v1"
    echo "imsa_pre_window_strategy=quiet-imsa-rx-60x1s"
    echo "imsa_pre_window_causal_target=fixed-quiet-receive-control-v1"
    echo "imsa_pre_window_causal_projection=receive-only-pump-package-v1"
    echo "imsa_pre_window_schedule=absolute-monotonic-v1"
    echo "imsa_pre_window_slots=60"
    echo "imsa_pre_window_slot_ms=1000"
    echo "imsa_pre_window_window_ms=60000"
    echo "imsa_pre_window_request_deadline_ms=900"
    echo "imsa_pre_window_max_lateness_ms=100"
    echo "imsa_pre_window_imsa_entry_drain_count=1"
    echo "imsa_pre_window_imsa_cutoff_drain_count=60"
    echo "imsa_pre_window_imsa_drain_checkpoints=61"
    echo "imsa_pre_window_imsa_indication_message_type=4"
    echo "imsa_pre_window_imsa_entry_drain_indication_cap=64"
    echo "imsa_pre_window_imsa_indication_cap_per_slot=64"
    echo "imsa_pre_window_imsa_type4_cap_exhaustion=invalid"
    echo "ims_wds_pre_window_entry_drain_count=1"
    echo "ims_wds_pre_window_entry_required_clean=1"
    echo "ims_wds_pre_window_cutoff_drain_count=1"
    echo "ims_wds_pre_window_drain_count=2"
    echo "ims_wds_pre_window_drain_iteration_cap=64"
    echo "ims_wds_pre_window_drain_cap_exhaustion=invalid"
    echo "ims_wds_pre_window_request_delta=0"
    echo "ims_wds_pre_window_transaction_delta=0"
    echo "ims_wds_pre_window_cutoff_offset_ms=60000"
    echo "ims_wds_pre_window_max_lateness_ms=100"
    echo "ims_wds_pre_window_event_time=host-boundary-only"
    echo "ims_wds_pre_window_observation=clean-entry-and-cutoff-rx-only-v1"
    echo "imsa_pre_window_endpoint_pump=continues-after-response-v1"
    echo "imsa_pre_window_status_contract=complete0-infrastructure-invalid1-semantic-continuity-invalid2-not-attempted3-v1"
    echo "imsa_pre_window_failure_reachability=upstream-no-pre-status3-attempted-invalid-terminal-v1"
    echo "imsa_pre_window_registration_requests=0"
    echo "imsa_pre_window_response_successes=0"
    echo "imsa_pre_window_registration_present=0"
    echo "imsa_pre_window_registration_nonzero=0"
    echo "imsa_pre_window_initial_transaction=3"
    echo "imsa_pre_window_transaction_delta=0"
    echo "imsa_pre_window_final_transaction=3"
    echo "imsa_pre_window_registration_observation=not-performed"
    echo "imsa_pre_reverse_filter_prepare=skipped"
    echo "imsa_pre_reverse_filter_query=skipped"
    echo "imsa_pre_reverse_filter_owner=forbidden"
    echo "post_pre_delay_schedule=absolute-monotonic-v1"
    echo "post_pre_delay_ms=8000"
    echo "post_pre_delay_deadline_offset_ms=68000"
    echo "nas_tail_common_role=fixed-reserve-no-send-supporting-schedule-v1"
    echo "nas_tail_projection=fixed-reserve-transaction-6-through-30-no-send-v1"
    echo "nas_tail_fixed_transaction_6_reserved=1"
    echo "nas_tail_fixed_transactions_7_30_reserved=24"
    echo "nas_tail_reserved_transaction_count=25"
    echo "nas_tail_fixed_request_wire_delta=0"
    echo "nas_tail_fixed_response_wire_delta=0"
    echo "nas_tail_cursor_delta=0"
    echo "nas_tail_schedule_delta=0"
    echo "nas_tail_receive_pump_delta=0"
    echo "nas_tail_final_qmi_wire_delta=0"
    echo "nas_tail_raw_retention=none"
    echo "nas_action_requests_sent=0"
    echo "nas_action_response_successes=0"
    echo "nas_action_transactions_reserved=1"
    echo "nas_action_schedule=absolute-monotonic-7x9s-v1"
    echo "nas_action_slots=7"
    echo "nas_action_slot_ms=9000"
    echo "nas_action_request_window_ms=900"
    echo "nas_action_rx_cutoff_ms=1000"
    echo "nas_action_tail_cutoff_ms=63000"
    echo "nas_action_total_continuity_horizon_ms=111000"
    echo "nas_action_message=nas-0x0022-initiate-network-register"
    echo "nas_action_tlv_hex=01010001"
    echo "nas_action_common_prefix_requests=5"
    echo "nas_action_common_prefix_bind_requests=1"
    echo "nas_action_common_prefix_serving_requests=1"
    echo "nas_action_common_prefix_aux_requests=3"
    echo "nas_action_common_prefix_registration=known-public-non-one-v1"
    echo "nas_action_initial_transaction=1"
    echo "nas_action_axis_transaction=6"
    echo "nas_tail_initial_transaction=7"
    echo "nas_tail_final_transaction=30"
    echo "nas_action_final_transaction=31"
    echo "nas_tail_reserved_tuple_count=24"
    echo "nas_tail_reserved_groups=6"
    echo "nas_tail_reserved_tuple_order=0x0024-0x004d-0x004f-0x0031-v1"
    echo "nas_tail_reserve_response_policy=type2-invalid-v1"
    echo "nas_tail_reserve_legacy_registration_one=0"
    echo "nas_action_response_contract=matching-qmi-success-v1"
    echo "nas_action_receive_iteration_cap=64"
    echo "nas_action_entry_ims_wds_drain_count=1"
    echo "nas_action_entry_imsa_drain_count=1"
    echo "nas_action_entry_drains_required_clean=1"
    echo "nas_action_ims_wds_imsa_receive_contract=clean-entry-unread-through-tail-cutoff-v1"
    echo "nas_owner_lifetime_second_start_role=fixed-close-at-cutoff-after-second-start-treatment-v1"
    echo "nas_owner_lifetime_action_offset_ms=63000"
    echo "nas_owner_lifetime_action_deadline_ms=100"
    echo "nas_owner_lifetime_entry_wds_drains=1"
    echo "nas_owner_lifetime_entry_wds_required_clean=1"
    echo "nas_owner_lifetime_explicit_nas_request_delta=0"
    echo "nas_owner_lifetime_explicit_nas_response_delta=0"
    echo "nas_owner_lifetime_nas_receive_pump_delta=0"
    echo "nas_owner_lifetime_nas_transaction_delta=0"
    echo "nas_owner_lifetime_ims_link_liveness_packet_delta=0"
    echo "nas_owner_lifetime_final_observer_role=fixed-common-primary-endpoint-observer-v1"
    echo "nas_owner_lifetime_readiness_role=post-primary-conditional-after-common-owner-release-v1"
    echo "nas_owner_lifetime_total_close_call_delta=0"
    echo "nas_owner_lifetime_close_boundary_delta=0"
    echo "nas_owner_lifetime_status_contract=complete0-infrastructure-invalid1-pretreatment-semantic-loss2-not-attempted3-v1"
    echo "nas_owner_lifetime_status_field_position=after-ims-link-liveness-status-v1"
    echo "nas_owner_lifetime_second_start_queue_role=fixed-unread-unpumped-private-until-common-cutoff-v1"
    echo "nas_owner_lifetime_raw_retention=none"
    echo "ims_link_liveness_causal_target=fixed-reserve-no-send-supporting-second-start-schedule-v1"
    echo "ims_link_liveness_treatment=packet-reservation-no-send-common-v1"
    echo "ims_link_liveness_packet_contract=icmpv6-type133-code0-reserved0-no-options-kernel-checksum-v1"
    echo "ims_link_liveness_transport_contract=raw-icmpv6-rmnet-data1-link-local-scoped-ff02-hoplimit255-v1"
    echo "ims_link_liveness_prior_rs_contract=ordinary-kernel-link-up-rs-common-not-first-traffic-v1"
    echo "ims_link_liveness_source_contract=one-usable-nontentative-link-local-transient-no-retention-v1"
    echo "ims_link_liveness_socket_contract=common-raw-icmpv6-preparation-no-send-v1"
    echo "ims_link_liveness_checksum_contract=built-kernel-icmpv6-pseudoheader-offset2-v1"
    echo "ims_link_liveness_kernel_raw_icmpv6_source_sha256=f792d79c359210913f36838a84bb36b8067830096d37a8e2bbb29c454e7699ce"
    echo "ims_link_liveness_kernel_addrconf_source_sha256=07873f2cab9081e0ffe8368367354432d9162e378cbcb5be2037a252f868bb16"
    echo "ims_link_liveness_kernel_ipv6_header_source_sha256=669cb9519f49760b7f90b27dd18b2e0de00996badeb4f25c0336b83ee96c1737"
    echo "ims_link_liveness_route_contract=scoped-ff02-no-route-mutation-v1"
    echo "ims_link_liveness_response_contract=no-application-receive-no-ra-credit-v1"
    echo "ims_link_liveness_first_connected_age_ms=110000"
    echo "ims_link_liveness_action_origin_offset_min_ms=37000"
    echo "ims_link_liveness_action_origin_offset_max_ms=44900"
    echo "ims_link_liveness_action_deadline_ms=100"
    echo "ims_link_liveness_nas_slot=4"
    echo "ims_link_liveness_terminal=1"
    echo "ims_link_liveness_deadline_met=1"
    echo "ims_link_liveness_entry_wds_drains=1"
    echo "ims_link_liveness_packet_submission_delta=0"
    echo "ims_link_liveness_qmi_wire_delta=0"
    echo "ims_link_liveness_nas_wire_delta=0"
    echo "ims_link_liveness_schedule_delta=0"
    echo "ims_link_liveness_nas_receive_pump_delta=0"
    echo "ims_link_liveness_second_start_role=fixed-common-before-second-start-treatment-v1"
    echo "ims_link_liveness_final_observer_role=fixed-common-primary-endpoint-observer-after-second-start-v1"
    echo "ims_link_liveness_entry_wds_drain_delta=0"
    echo "ims_link_liveness_application_receive_delta=0"
    echo "ims_link_liveness_raw_retention=none"
    echo "ims_wds_second_start_causal_target=strict-persistent-ims-wds-disconnect-after-action-terminal-through-fixed-final-continuity-v1"
    echo "ims_wds_second_start_treatment=accepted-second-same-owner-ims-wds-start-once-v1"
    echo "ims_wds_second_start_action_offset_ms=46000"
    echo "ims_wds_second_start_send_deadline_ms=100"
    echo "ims_wds_second_start_response_window_ms=900"
    echo "ims_wds_second_start_action_deadline_ms=1000"
    echo "ims_wds_second_start_nas_slot=5"
    echo "ims_wds_second_start_entry_wds_drains=1"
    echo "ims_wds_second_start_exit_wds_drains=1"
    echo "ims_wds_second_start_drains_required_clean=1"
    echo "ims_wds_second_start_mux_id=2"
    echo "ims_wds_second_start_subscription_id=2"
    echo "ims_wds_second_start_ip_family=6"
    echo "ims_wds_second_start_message_id=0x0020"
    echo "ims_wds_second_start_transaction=8"
    echo "ims_wds_second_start_next_transaction=9"
    echo "ims_wds_second_start_request_tlv_order=0x19-family6-0x31-profile3gpp1-0x32-profile3gpp2-ff-0x35-call-type1-v1"
    echo "ims_wds_second_start_accepted_response_contract=qmi-result0-exact-sole-nonzero-handle-value-discarded-v1"
    echo "ims_wds_second_start_no_effect_contract=invalid-not-accepted-v1"
    echo "ims_wds_second_start_transition_contract=clean-pre-window-post-wds-no-continuity-transition-v1"
    echo "ims_wds_second_start_owner_delta=0"
    echo "ims_wds_second_start_new_client_delta=0"
    echo "ims_wds_second_start_stop_request_delta=0"
    echo "ims_wds_second_start_link_configuration_delta=0"
    echo "ims_wds_second_start_nas_request_delta=0"
    echo "ims_wds_second_start_imsa_request_delta=0"
    echo "ims_wds_second_start_router_solicitation_delta=0"
    echo "ims_wds_second_start_explicit_request_delta=1"
    echo "ims_wds_second_start_explicit_response_delta=1"
    echo "ims_wds_second_start_reservation_delta=-1"
    echo "ims_wds_second_start_transaction_delta=0"
    echo "ims_wds_second_start_status_contract=complete0-infrastructure-invalid1-semantic-continuity-loss-invalid2-not-attempted3-v1"
    echo "ims_wds_second_start_status_field_position=after-nas-owner-lifetime-status-v1"
    echo "ims_wds_second_start_raw_retention=none"
    # @ref LLP 0157#v36-privacy-closed-ims-wds-second-start-rejection-class-projection
    # — bind the fresh product identity to the universal closed class field.
    echo "ims_wds_second_start_rejection_class_projection=$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION"
    echo "ims_wds_second_start_rejection_class_field_position=after-failed-check-universal-v1"
    echo "ims_wds_second_start_rejection_class_raw_retention=none"
    echo "continuity_primary_endpoint=persistent-strict-disconnected-after-second-start-terminal-through-final-v1"
    echo "continuity_primary_endpoint_boundary_match_required=0"
    echo "continuity_event_time=host-consumption-secondary"
    echo "nas_continuity_status_contract=survived0-target-disconnected2-non-target3-v1"
    echo "ims_final_observation_continue_after_ready=1"
    echo "ims_final_observation_survival_imsa_status=4"
    echo "ims_final_observation_survival_final_window_status=0"
    echo "ims_final_observation_target_disconnected_imsa_status=5"
    echo "ims_final_observation_target_disconnected_final_window_status=2"
    echo "ims_final_observation_non_target_imsa_status=6"
    echo "ims_final_observation_non_target_final_window_status=2"
    echo "ims_final_observation_imsa_registration_request_count=0"
    echo "ims_final_observation_imsa_voice_request_count=0"
    echo "ims_final_observation_ims_wds_request_delta=0"
    echo "ims_final_observation_max_lateness_ms=100"
    echo "ims_final_observation_prerequisite_classifier=first-failing-v1"
    echo "ims_final_observation_readiness=sealed-before-post-outcome-queries"
    echo "ims_final_observation_registration_deadline_offset_ms=1000"
    echo "ims_final_observation_request_timeout_ms=900"
    echo "ims_final_observation_schedule=absolute-monotonic-v1"
    echo "ims_final_observation_slot_ms=3000"
    echo "ims_final_observation_slots=16"
    echo "ims_final_observation_strategy=quiet-wds-rx-16x3s"
    echo "ims_final_observation_subslot_ms=1000"
    echo "ims_final_observation_voice_deadline_offset_ms=2000"
    echo "ims_final_observation_wds_cutoff_offset_ms=48000"
    echo "ims_final_observation_wds_drain_count=33"
    echo "ims_final_observation_wds_post_subslots_offset_ms=2000"
    echo "ims_final_observation_wds_slot_start_offset_ms=0"
    echo "ims_final_observation_window_ms=48000"
    echo "ims_wds_bearer_age_bucket_cap=24plus"
    echo "ims_wds_bearer_age_bucket_ms=5000"
    echo "ims_wds_disconnect_cause_projection=closed-v2-cm"
    echo "ims_wds_failure_recovery_window_ms=3000"
    echo "ims_wds_final_age_bucket_cap=16plus"
    echo "ims_wds_final_age_bucket_ms=3000"
    echo "nas_registration_role=informational-closed-boolean-v1"
    echo "post_outcome_readiness_contract=imsa-registration-and-services-two-absolute-1s-slots-v1"
    echo "post_outcome_readiness_only_after_continuity_terminal=1"
    echo "post_outcome_readiness_slots=2"
    echo "post_outcome_readiness_slot_ms=1000"
    echo "post_outcome_readiness_request_timeout_ms=900"
    echo "post_outcome_readiness_receive_iteration_cap=64"
    echo "post_outcome_readiness_registration_requests=1"
    echo "post_outcome_readiness_service_requests=1"
    echo "post_outcome_readiness_initial_imsa_transaction=3"
    echo "post_outcome_readiness_final_imsa_transaction=5"
    echo "post_outcome_readiness_retention=registration-ready-and-voice-ready-wwan-booleans-only-v1"
    echo "pdc_qms_contract=bootstrap-vs-call-admission-v1"
    echo "pdc_target_selector_contract=compile-time-minus1-call-admission-blocked-v1"
    echo "runner_child_status_contract=closed-reducer-primary-v3"
    echo "runner_launch_receipt_schema=nclear-rung17b-ims-diagnostic-launch-v16"
    echo "runner_failure_receipt_schema=nclear-rung17b-ims-diagnostic-failure-v16"
    echo "runner_result_receipt_schema=nclear-rung17b-ims-diagnostic-result-v19"
    echo "runner_success_summary_field_count=$diagnostic_runner_success_summary_field_count"
    echo "nas_owner_lifetime_receipt_projection=launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1"
    echo "ims_wds_second_start_receipt_projection=launch-failure-selected-strategy-expected-nine-success-observed-status-nine-v1"
    echo "payload_done_public_physical_lines=81"
    echo "payload_done_private_v18_physical_lines=80"
    echo "payload_done_normalization=public-v19-to-private-v18-v1"
    echo "target_credit=none"
    echo "ims_owner_connected_indication_required=1"
    echo "ims_owner_connection_status_request_count=0"
    echo "ims_owner_immediate_settings_transaction=0"
    echo "ims_owner_link_configuration_phase=post-dfs"
    echo "ims_owner_post_dfs_settings_transaction=7"
    echo "ims_owner_post_dfs_settings_request_count=1"
    echo "ims_owner_total_settings_request_count=1"
    echo "wds_policy_settings_request_count=0"
    echo "nas_action_strategy=$RUNG17B_DIAGNOSTIC_NAS_TAIL_STRATEGY"
    echo "nas_tail_transactions_reserved=25"
    echo "nas_tail_requests=0"
    echo "nas_tail_responses=0"
    echo "nas_total_requests_sent=5"
    echo "nas_total_responses=5"
    echo "ims_link_liveness_packets_reserved=$diagnostic_ims_link_liveness_packets_reserved"
    echo "ims_link_liveness_packets_sent=$diagnostic_ims_link_liveness_packets_sent"
    echo "ims_link_liveness_send_successes=$diagnostic_ims_link_liveness_send_successes"
    echo "nas_owner_lifetime_close_at_cutoff_strategy=$diagnostic_nas_owner_lifetime_close_at_cutoff_strategy"
    echo "nas_owner_lifetime_retain_through_continuity_strategy=$diagnostic_nas_owner_lifetime_retain_through_continuity_strategy"
    echo "nas_owner_lifetime_cutoff_terminal=1"
    echo "nas_owner_lifetime_deadline_met=1"
    echo "nas_owner_lifetime_owner_closed_at_cutoff=$diagnostic_nas_owner_lifetime_owner_closed_at_cutoff"
    echo "nas_owner_lifetime_owner_retained_at_cutoff=$diagnostic_nas_owner_lifetime_owner_retained_at_cutoff"
    echo "nas_owner_lifetime_owner_released_after_continuity=$diagnostic_nas_owner_lifetime_owner_released_after_continuity"
    echo "nas_owner_lifetime_total_close_calls=1"
    echo "ims_wds_second_start_reserve_strategy=$diagnostic_ims_wds_second_start_reserve_strategy"
    echo "ims_wds_second_start_send_strategy=$diagnostic_ims_wds_second_start_send_strategy"
    echo "ims_wds_second_start_terminal=1"
    echo "ims_wds_second_start_deadline_met=1"
    echo "ims_wds_second_start_wds_drains=2"
    echo "ims_wds_second_start_transactions_reserved=$diagnostic_ims_wds_second_start_transactions_reserved"
    echo "ims_wds_second_start_requests_sent=$diagnostic_ims_wds_second_start_requests_sent"
    echo "ims_wds_second_start_response_successes=$diagnostic_ims_wds_second_start_response_successes"
    echo "ims_wds_second_start_accepted=$diagnostic_ims_wds_second_start_accepted"
    echo "diagnostic_experiment=$diagnostic_experiment"
}

# @ref LLP 0157#imss-registration-enable-edge — this matched reserve/send
# pair exercises one typed, idempotent control edge only when the modem already
# reports IMS registration service enabled.  It is not a replay of a stock
# pre-registration write; the stock oracle registered before every setter.
emit_imss_registration_enable_contract() {
    local set_requests=0
    [ "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" = "reserve" ] ||
        set_requests=1
    echo "diagnostic_experiment=$diagnostic_experiment"
    echo "call_action=compile-time-disabled"
    echo "cellular_ui_publication=disabled-diagnostic"
    echo "dial_literal=invalid-diagnostic-sentinel"
    echo "target=diagnostic-none"
    echo "target_credit=none"
    echo "imss_registration_enable_arm=$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM"
    echo "imss_registration_enable_causal_class=novel-idempotent-action-edge-not-stock-trigger-v1"
    echo "imss_registration_enable_owner=retained-provisioned-secondary-binding1-v1"
    echo "imss_registration_enable_insertion=after-same-owner-post-dfs-settings-before-imsa-positive-observer-v1"
    echo "imss_registration_enable_pre_message=0x0090"
    echo "imss_registration_enable_pre_request_body_bytes=0"
    echo "imss_registration_enable_pre_response_tlv=0x19-len1-bool-v1"
    echo "imss_registration_enable_pre_required_present=1"
    echo "imss_registration_enable_pre_required_value=1"
    echo "imss_registration_enable_disabled_baseline_policy=refuse-before-write-v1"
    echo "imss_registration_enable_set_message=0x008f"
    echo "imss_registration_enable_set_request_body_bytes=4"
    echo "imss_registration_enable_set_request_body_hex=18010001"
    echo "imss_registration_enable_set_request_tlv=0x18-len1-value1-v1"
    echo "imss_registration_enable_set_response=exact-standard-result-only-14-bytes-success-v1"
    echo "imss_registration_enable_set_requests=$set_requests"
    echo "imss_registration_enable_transactions_reserved=$((1 - set_requests))"
    echo "imss_registration_enable_post_message=0x0090"
    echo "imss_registration_enable_post_delay_ms=250"
    echo "imss_registration_enable_post_required_present=1"
    echo "imss_registration_enable_post_required_value=1"
    echo "imss_registration_enable_value_delta=0"
    echo "imss_registration_enable_restore_requests=0"
    echo "imsa_pre_observation=positive-admitting-active-queries-v1"
    echo "imsa_pre_observation_attempts=60"
    echo "imsa_pre_observation_interval_ms=1000"
    echo "imsa_pre_observation_accepts=registration-state1-or-state2-v1"
    echo "imsa_final_observation=registration-and-voice-readiness-active-queries-v1"
    echo "imsa_final_observation_attempts=16"
    echo "imsa_final_observation_interval_ms=3000"
    echo "imsa_final_observation_accepts=registration2-voice2-wwan1-v1"
    echo "imsa_fixed_window=0"
    echo "wms_transport_query_requests_sent=0"
    echo "ims_wds_second_start_requests_sent=0"
    echo "nas_auto_register_requests_sent=0"
    if [ "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY" = \
            "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2" ]; then
        # The successor does not change the typed modem action.  It changes the
        # reserve release gate so the known state-0 target disconnect can reach
        # the already-built one-shot treatment, then freezes all ten admitted
        # control/treatment comparisons in the artifact identity.
        # @ref LLP 0157#imss-registration-enable-edge — the invalid 172 reserve
        # is historical; only a fresh, exact v2 control may release one send.
        echo "imss_registration_enable_control_policy=$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V2"
        echo "imss_registration_enable_identity_schema=target-disconnect-or-clean-control-v2"
        echo "causal_contract=true-to-true-imss-008f-reserve-vs-send-v2"
        echo "reserve_release_contract=baseline-true-state0-target-disconnected-or-clean-timeout-v1"
        echo "treatment_matrix_contract=two-control-by-five-treatment-endpoints-v1"
        echo "wrapper_tail_contract=exact-buffered-wrapper-pid1-tail-through-eof-v1"
        echo "attempt_policy=one-physical-attempt-per-arm-no-retry-v1"
        echo "control_endpoint_1=target-disconnected-state0"
        echo "control_endpoint_2=survived-window-state0"
        echo "treatment_endpoint_1=target-disconnected-state0"
        echo "treatment_endpoint_2=survived-window-state0"
        echo "treatment_endpoint_3=target-disconnected-registration-progress"
        echo "treatment_endpoint_4=survived-window-registration-progress"
        echo "treatment_endpoint_5=registered-voice-ready"
        echo "comparison_matrix_rows=10"
        echo "comparison_matrix_01=control-target-disconnected-state0__treatment-target-disconnected-state0__comparison-same-target-endpoint__effect-neutral"
        echo "comparison_matrix_02=control-target-disconnected-state0__treatment-survived-window-state0__comparison-bearer-survival-progress__effect-progress"
        echo "comparison_matrix_03=control-target-disconnected-state0__treatment-target-disconnected-registration-progress__comparison-ims-progress-before-disconnect__effect-progress"
        echo "comparison_matrix_04=control-target-disconnected-state0__treatment-survived-window-registration-progress__comparison-ims-and-bearer-progress__effect-progress"
        echo "comparison_matrix_05=control-target-disconnected-state0__treatment-registered-voice-ready__comparison-registered-voice-ready__effect-ready"
        echo "comparison_matrix_06=control-survived-window-state0__treatment-target-disconnected-state0__comparison-bearer-regression__effect-regression"
        echo "comparison_matrix_07=control-survived-window-state0__treatment-survived-window-state0__comparison-same-clean-endpoint__effect-neutral"
        echo "comparison_matrix_08=control-survived-window-state0__treatment-target-disconnected-registration-progress__comparison-ims-progress-with-bearer-regression__effect-mixed"
        echo "comparison_matrix_09=control-survived-window-state0__treatment-survived-window-registration-progress__comparison-ims-registration-progress__effect-progress"
        echo "comparison_matrix_10=control-survived-window-state0__treatment-registered-voice-ready__comparison-registered-voice-ready__effect-ready"
        echo "runner_summary_schema=nclear-imss-enable-edge-v2"
        echo "runner_reducer_schema=nclear-imss-enable-edge-v2"
    elif [ "$RUNG17B_IMSS_REGISTRATION_ENABLE_CONTROL_POLICY" = \
            "$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3" ]; then
        # V3 keeps the exact v2 modem action and comparison matrix.  Only the
        # closed parser boundary and privacy-closed reducer failure channel
        # advance, under a fresh explicit selector and artifact generation.
        # @ref LLP 0157#imss-registration-enable-edge — image 174 was consumed
        # by an unclassified parser refusal; 176/177 are a fresh one-shot pair.
        echo "imss_registration_enable_control_policy=$IMSS_REGISTRATION_ENABLE_CONTROL_POLICY_V3"
        echo "imss_registration_enable_identity_schema=closed-parser-and-sentinel-control-v3"
        echo "causal_contract=true-to-true-imss-008f-reserve-vs-send-v2"
        echo "reserve_release_contract=baseline-true-state0-target-disconnected-or-clean-timeout-v1"
        echo "treatment_matrix_contract=two-control-by-five-treatment-endpoints-v1"
        echo "wrapper_tail_contract=exact-buffered-wrapper-pid1-tail-through-eof-v1"
        echo "parser_contract=crlf-uint32-sentinels-pre-dispatch-tick-closed-v1"
        echo "reducer_failure_contract=single-allowlisted-code-no-raw-v1"
        echo "attempt_policy=one-physical-attempt-per-arm-no-retry-v1"
        echo "control_endpoint_1=target-disconnected-state0"
        echo "control_endpoint_2=survived-window-state0"
        echo "treatment_endpoint_1=target-disconnected-state0"
        echo "treatment_endpoint_2=survived-window-state0"
        echo "treatment_endpoint_3=target-disconnected-registration-progress"
        echo "treatment_endpoint_4=survived-window-registration-progress"
        echo "treatment_endpoint_5=registered-voice-ready"
        echo "comparison_matrix_rows=10"
        echo "comparison_matrix_01=control-target-disconnected-state0__treatment-target-disconnected-state0__comparison-same-target-endpoint__effect-neutral"
        echo "comparison_matrix_02=control-target-disconnected-state0__treatment-survived-window-state0__comparison-bearer-survival-progress__effect-progress"
        echo "comparison_matrix_03=control-target-disconnected-state0__treatment-target-disconnected-registration-progress__comparison-ims-progress-before-disconnect__effect-progress"
        echo "comparison_matrix_04=control-target-disconnected-state0__treatment-survived-window-registration-progress__comparison-ims-and-bearer-progress__effect-progress"
        echo "comparison_matrix_05=control-target-disconnected-state0__treatment-registered-voice-ready__comparison-registered-voice-ready__effect-ready"
        echo "comparison_matrix_06=control-survived-window-state0__treatment-target-disconnected-state0__comparison-bearer-regression__effect-regression"
        echo "comparison_matrix_07=control-survived-window-state0__treatment-survived-window-state0__comparison-same-clean-endpoint__effect-neutral"
        echo "comparison_matrix_08=control-survived-window-state0__treatment-target-disconnected-registration-progress__comparison-ims-progress-with-bearer-regression__effect-mixed"
        echo "comparison_matrix_09=control-survived-window-state0__treatment-survived-window-registration-progress__comparison-ims-registration-progress__effect-progress"
        echo "comparison_matrix_10=control-survived-window-state0__treatment-registered-voice-ready__comparison-registered-voice-ready__effect-ready"
        echo "runner_summary_schema=nclear-imss-enable-edge-v3"
        echo "runner_reducer_schema=nclear-imss-enable-edge-v3"
    else
        echo "runner_reducer_schema=nclear-imss-enable-edge-v1"
    fi
    echo "runner_success_summary_field_count=12"
}

emit_ims_dcm_discovery_contract() {
    echo "diagnostic_experiment=ims-dcm-service-770-native-responder-discovery-no-dial-v1"
    echo "call_action=compile-time-disabled"
    echo "ims_dcm_server=forked-child-before-modem-bootstrap"
    echo "ims_dcm_link_addr_response=standard-success-only"
    echo "ims_dcm_service_enable_status_response=standard-success-only"
    echo "ims_dcm_pdp_activate_response=result-pdp-id-0x10-cookie-0x11-instance-0x12"
    echo "ims_dcm_pdp_activate_indication=result-pdp-id-0x01-cookie-0x10-link-0x11-instance-0x12-after-ims-interface-global-ipv6"
    echo "imsa_pre_observation=active-registration-queries-v1"
    echo "imsa_pre_observation_attempts=90"
    echo "imsa_pre_observation_interval_ms=1000"
    echo "post_registration=dfs-socket-handshake-then-registration-and-voice-readiness"
    echo "imsa_fixed_window=0"
}
emit_diagnostic_contract() {
    if [ "$RUNG17B_IMS_DCM_DISCOVERY" = "1" ]; then
        emit_ims_dcm_discovery_contract
    elif [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" ]; then
        emit_imss_registration_enable_contract
    else
        emit_v36_diagnostic_contract
    fi
}
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ] &&
        { [ -n "$RUNG17B_PUBLIC_TEST_DIAL" ] ||
          [ -n "$RUNG17B_TARGET_MANIFEST" ]; }; then
    die "the no-dial IMS diagnostic forbids a public dial or target manifest"
fi
if [ -n "$RUNG17B_PUBLIC_TEST_DIAL" ] || [ -n "$RUNG17B_TARGET_MANIFEST" ]; then
    die "this rung-17 data/IMS-diagnostic builder forbids call-enabled inputs; use a dedicated admitted rung-17b release builder"
fi
module_signing_cert_files=()
module_signing_state_before=""
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    [ -n "$MODULE_SIGNING_CERTS_STATE_DIR" ] ||
        die "the v36 IMS diagnostic requires a pinned module-signing state"
    case "$MODULE_SIGNING_CERTS_STATE_DIR" in
        /*) ;;
        *) die "MODULE_SIGNING_CERTS_STATE_DIR must be absolute" ;;
    esac
    [ -d "$MODULE_SIGNING_CERTS_STATE_DIR" ] &&
        [ ! -L "$MODULE_SIGNING_CERTS_STATE_DIR" ] ||
        die "the module-signing state must be a real directory"
    for certs_state_file in x509.genkey signing_key.pem \
            .signing_key.pem.cmd signing_key.x509 .signing_key.x509.cmd; do
        require_file "$MODULE_SIGNING_CERTS_STATE_DIR/$certs_state_file"
        [ ! -L "$MODULE_SIGNING_CERTS_STATE_DIR/$certs_state_file" ] ||
            die "the module-signing state must not contain symlinks"
        module_signing_cert_files+=(
            "$MODULE_SIGNING_CERTS_STATE_DIR/$certs_state_file"
        )
    done
    # @ref LLP 0157#17b-phone-call — matched diagnostic images must embed one
    # admitted trust state, not independently generated build entropy.
    module_signing_state_before="$(sha256sum "${module_signing_cert_files[@]}")"
fi
command -v timeout >/dev/null 2>&1 || die "timeout is required"
[ "$(git -C "$KERNEL_BASE" rev-parse "$BASE_KERNEL_COMMIT^{commit}")" = "$BASE_KERNEL_COMMIT" ] ||
    die "known-good kernel commit is unavailable"
require_git_blob_sha256 "$KERNEL_BASE" "$BASE_KERNEL_COMMIT" \
    "net/ipv6/raw.c" \
    "$IMS_LINK_LIVENESS_KERNEL_RAW_ICMPV6_SOURCE_SHA256"
require_git_blob_sha256 "$KERNEL_BASE" "$BASE_KERNEL_COMMIT" \
    "net/ipv6/addrconf.c" \
    "$IMS_LINK_LIVENESS_KERNEL_ADDRCONF_SOURCE_SHA256"
require_git_blob_sha256 "$KERNEL_BASE" "$BASE_KERNEL_COMMIT" \
    "include/net/ipv6.h" \
    "$IMS_LINK_LIVENESS_KERNEL_IPV6_HEADER_SOURCE_SHA256"
[ "$(git -C "$REPO_ROOT" rev-parse "$BASE_INIT_SOURCE_COMMIT^{commit}")" = "$BASE_INIT_SOURCE_COMMIT" ] ||
    die "known-good acm-163 init source commit is unavailable"
[ "$(git -C "$REPO_ROOT" show "$BASE_INIT_SOURCE_COMMIT:src/phase0/nothing-builtin-init/expose-init.c" |
        sha256sum | awk '{ print $1 }')" = "$BASE_INIT_SOURCE_SHA256" ] ||
    die "known-good acm-163 init source no longer has its recorded identity"
[ "$(git -C "$QRTR_SOURCE" rev-parse HEAD)" = "$QRTR_SOURCE_COMMIT" ] ||
    die "qrtr source is not the pinned upstream commit"
[ -z "$(git -C "$QRTR_SOURCE" status --short)" ] ||
    die "qrtr source tree is dirty"
[ "$(git -C "$RMTFS_SOURCE" rev-parse HEAD)" = "$RMTFS_SOURCE_COMMIT" ] ||
    die "rmtfs source is not the pinned upstream commit"
[ -z "$(git -C "$RMTFS_SOURCE" status --short)" ] ||
    die "rmtfs source tree is dirty"
[ "$(git -C "$PD_MAPPER_SOURCE" rev-parse HEAD)" = "$PD_MAPPER_SOURCE_COMMIT" ] ||
    die "pd-mapper source is not the pinned upstream commit"
[ -z "$(git -C "$PD_MAPPER_SOURCE" status --short)" ] ||
    die "pd-mapper source tree is dirty"
[ "$(git -C "$TQFTPSERV_SOURCE" rev-parse HEAD)" = "$TQFTPSERV_SOURCE_COMMIT" ] ||
    die "tqftpserv source is not the pinned upstream commit"
[ -z "$(git -C "$TQFTPSERV_SOURCE" status --short)" ] ||
    die "tqftpserv source tree is dirty"
require_sha256 "$BASE_ARTIFACT/boot.img" "$BASE_BOOT_SHA256"
require_sha256 "$BASE_KERNEL_OUT/arch/arm64/boot/Image" "$BASE_KERNEL_IMAGE_SHA256"
require_sha256 "$BASE_ROOT/expose-init" "$BASE_INIT_BINARY_SHA256"
require_sha256 "$BASE_ROOT/expose-modules.load" "$BASE_MODULE_LIST_SHA256"
require_file "$PAYLOAD"
require_file "$TOOL_SOURCE"
require_file "$SND_SPEAKER_CONTROLS"
require_file "$SND_AGMPLAY"
require_file "$SND_AGM_DEVNODES"
require_file "$QMI_CELLULAR_SOURCE"
require_file "$QMI_PDC_WIRE"
require_file "$QMI_IMSS_WIRE"
require_file "$QMI_VOICE_WIRE"
require_file "$QMI_WDS_WIRE"
require_file "$RUNG17B_DATA_WIRE"
require_file "$RUNG17B_PEER_WIRE"
require_file "$RUNG17B_TARGET_RUNTIME"
require_file "$RUNG17B_TARGET_GENERATOR"
require_file "$KERNEL_BUILD_SCRIPT"
require_file "$STAGE0_COMMANDS"
require_file "$STAGE0_VALIDATE"
require_file "$STAGE0_CDISPATCH"
require_file "$STAGE0_GEN_REGISTRY"
require_file "$STAGE0_LIFECYCLE_TEST"
require_file "$QMI_PDC_WIRE_TEST"
require_file "$QMI_IMSS_WIRE_TEST"
require_file "$QMI_WDS_WIRE_TEST"
require_file "$FETCH_SOURCE"
require_sha256 "$EXACT_HOST" "$EXACT_HOST_SHA256"
require_file "$RMTFS_PATCH"
require_file "$PD_MAPPER_PATCH"
require_file "$SSR_BRIDGE_PATCH"
if [ -n "$QMI_TRACE_PATCH" ]; then
    require_file "$QMI_TRACE_PATCH"
fi
require_file "$EXACT_MODULE_MANIFEST"
require_file "$STOCK_BOOT"
require_file "$TRUSTED_KEY"
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ] &&
        [ -n "$(git -C "$REPO_ROOT" status --porcelain)" ]; then
    die "the IMS diagnostic requires a clean committed source snapshot"
fi
require_sha256 "$SMP2P_STAGE/smp2p.ko" "$SMP2P_SHA256"
require_sha256 "$SMP2P_STAGE/smp2p_sleepstate.ko" "$SMP2P_SLEEPSTATE_SHA256"
require_sha256 "$SMP2P_STAGE/qrtr-smd.ko" "$QRTR_SMD_SHA256"
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    require_file "$AUDIO_STAGE/stage.sha256"
    (cd "$AUDIO_STAGE" && sha256sum -c --quiet stage.sha256) ||
        die "the retained audio module/ADSP stage failed its full SHA-256 manifest"
    for audio_module in smp2p.ko smp2p_sleepstate.ko \
            qti-fixed-regulator.ko "${AUDIO_DLKM_APPEND[@]}"; do
        require_file "$AUDIO_STAGE/modules/$audio_module"
    done
    require_file "$AUDIO_STAGE/adsp-fw/adsp.mdt"
    require_sha256 "$AUDIO_STAGE/adsp-fw/adspua.jsn" \
        "982a99853495e34726b8e44697fdfad303334de0a67cbf6cde306c8f1731000b"
    require_sha256 "$STAGE2_AUDIO_BINARIES/expose-agm-call-audio" \
        "$AGM_CALL_AUDIO_SHA256"
    require_sha256 "$STAGE2_AUDIO_BINARIES/expose-open-adsprpcd" \
        "$OPEN_FASTRPC_AUDIO_SHA256"
    require_sha256 "$ACDB_SOURCE_DIR/QRD_kera_acdb_cal.acdb" \
        "$ACDB_CAL_SHA256"
    require_sha256 "$ACDB_SOURCE_DIR/QRD_kera_workspaceFileXml.qwsp" \
        "$ACDB_QWSP_SHA256"
    require_sha256 "$AW882XX_ACF_SOURCE" "$AW882XX_ACF_SHA256"
    require_sha256 "$FASTRPC_KERNEL_MODULE_SOURCE" \
        "$FASTRPC_KERNEL_MODULE_SHA256"
    [ "$(modinfo -F name "$FASTRPC_KERNEL_MODULE_SOURCE")" = \
        "frpc_adsprpc" ] || die "the retained FastRPC module name changed"
    [ "$(modinfo -F depends "$FASTRPC_KERNEL_MODULE_SOURCE")" = \
        "qcom-scm,mem_buf_dev,pdr_interface" ] ||
        die "the retained FastRPC module dependency closure changed"
fi
grep -Fqx "$SMP2P_SHA256 smp2p.ko" "$EXACT_MODULE_MANIFEST" ||
    die "smp2p.ko is not pinned by the exact 2601281407 manifest"
grep -Fqx "$SMP2P_SLEEPSTATE_SHA256 smp2p_sleepstate.ko" "$EXACT_MODULE_MANIFEST" ||
    die "smp2p_sleepstate.ko is not pinned by the exact 2601281407 manifest"
grep -Fqx "$QRTR_SMD_SHA256 qrtr-smd.ko" "$EXACT_MODULE_MANIFEST" ||
    die "qrtr-smd.ko is not pinned by the exact 2601281407 manifest"

expected_payload_risk="persistent_filesystem_write"
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    expected_payload_risk="runtime_mutation"
fi
python3 - "$REPO_ROOT" "$PAYLOAD" "$expected_payload_risk" <<'PYEOF' || die "payload failed stage0 validation"
import json
import os
import sys

repo, payload, expected_risk = sys.argv[1:]
sys.path.insert(0, os.path.join(repo, "tools", "stage0-check"))
import cdispatch
import validate

dispatch = cdispatch.parse_dispatch(os.path.join(
    repo, "src", "phase0", "nothing-builtin-init", "payload", "expose-tool.c"))
registry = json.load(open(os.path.join(repo, "tools", "stage0-check", "commands.json")))
manifest = validate.validate_recipe(payload, registry, dispatch)
if manifest["errors"]:
    print("payload errors:", manifest["errors"], file=sys.stderr)
    sys.exit(1)
if manifest["max_risk_class"] != expected_risk:
    print("payload risk class changed:", manifest["max_risk_class"], file=sys.stderr)
    sys.exit(1)
PYEOF

if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ] &&
        [ -n "$(git -C "$REPO_ROOT" status --porcelain)" ]; then
    die "the IMS diagnostic source snapshot changed during preflight"
fi

tmp_lifecycle_dir="$(mktemp -d)"
tmp_init_source=""
tmp_rmtfs_source=""
tmp_pd_mapper_source=""
target_include_dir=""
module_load_passes=2
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    module_load_passes=6
fi
cleanup() {
    rm -rf -- "$tmp_lifecycle_dir"
    [ -z "$tmp_init_source" ] || rm -f -- "$tmp_init_source"
    [ -z "$tmp_rmtfs_source" ] || rm -rf -- "$tmp_rmtfs_source"
    [ -z "$tmp_pd_mapper_source" ] || rm -rf -- "$tmp_pd_mapper_source"
    [ -z "$target_include_dir" ] || rm -rf -- "$target_include_dir"
}
trap cleanup EXIT

# Exercise the production translation unit's child lifecycle, anonymous
# buffered transcript, EAGAIN/short-write handling, and RLIMIT_FSIZE cap with
# the Builder2 host kernel before creating either output directory.
# @ref LLP 0157#17b-phone-call — a no-dial discriminator may boot only after
# its exact lossless evidence transport has passed the native lifecycle gate.
"$HOST_CC" -O2 -Wall -Wextra -Werror \
    -o "$tmp_lifecycle_dir/test-stage0-child-lifecycle" \
    "$STAGE0_LIFECYCLE_TEST"
timeout 30 "$tmp_lifecycle_dir/test-stage0-child-lifecycle" \
    >"$tmp_lifecycle_dir/result.txt"
grep -Fqx 'stage0_child_lifecycle_tests=PASS' \
    "$tmp_lifecycle_dir/result.txt" ||
    die "native Stage0 child lifecycle gate did not pass exactly"

# Exercise the exact WDS indication grammar and the sticky, single-credit
# IPv6 CONNECTED state used by the passive-owner experiment.
# @ref LLP 0157#17b-phone-call — malformed, disconnected, reconfiguration,
# wrong-family, and duplicate indications are non-credit before image build.
qmi_wds_wire_cppflags=(
    -DEXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER=1
    -DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE=1
    -DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24=1
    -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE=1
    -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE=1
    -DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE=1
    -DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF=1
    -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE=1
    -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION=1
)
case "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" in
    reserve-second-same-owner-ims-wds-start)
        qmi_wds_wire_cppflags+=(
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE=1
        )
        ;;
    send-second-same-owner-ims-wds-start-once)
        qmi_wds_wire_cppflags+=(
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE=1
        )
        ;;
esac
"$HOST_CC" -std=c11 -O2 -Wall -Wextra -Werror \
    "${qmi_wds_wire_cppflags[@]}" \
    -o "$tmp_lifecycle_dir/test-qmi-wds-wire" \
    "$QMI_WDS_WIRE_TEST"
"$tmp_lifecycle_dir/test-qmi-wds-wire" \
    >"$tmp_lifecycle_dir/qmi-wds-wire-result.txt"
grep -Fqx 'qmi_wds_wire_tests=PASS' \
    "$tmp_lifecycle_dir/qmi-wds-wire-result.txt" ||
    die "native QMI WDS wire gate did not pass exactly"

# Exercise the exact read-only PDC/QMS request and completion grammar used by
# the bootstrap-vs-call-admission split before creating an image.
# @ref LLP 0157#17b-phone-call — targetless diagnostic bootstrap must not
# weaken the selected-config and config-info wire validation it depends on.
"$HOST_CC" -std=c11 -O2 -Wall -Wextra -Werror -pedantic \
    -o "$tmp_lifecycle_dir/test-qmi-pdc-wire" \
    "$QMI_PDC_WIRE_TEST"
"$tmp_lifecycle_dir/test-qmi-pdc-wire" \
    >"$tmp_lifecycle_dir/qmi-pdc-wire-result.txt"
grep -Fqx 'qmi_pdc_wire_tests=PASS' \
    "$tmp_lifecycle_dir/qmi-pdc-wire-result.txt" ||
    die "native QMI PDC wire gate did not pass exactly"

# Exercise the exact typed IMSS GET/SET grammar even for historical images;
# this keeps the newly admitted edge inseparable from its strict parser.
# @ref LLP 0157#imss-registration-enable-edge — malformed, duplicate, absent,
# non-Boolean, or nonstandard responses cannot authorize a setter request.
"$HOST_CC" -std=c11 -O2 -Wall -Wextra -Werror -pedantic \
    -o "$tmp_lifecycle_dir/test-qmi-imss-wire" \
    "$QMI_IMSS_WIRE_TEST"
"$tmp_lifecycle_dir/test-qmi-imss-wire" \
    >"$tmp_lifecycle_dir/qmi-imss-wire-result.txt"
grep -Fqx 'qmi_imss_wire_tests=PASS' \
    "$tmp_lifecycle_dir/qmi-imss-wire-result.txt" ||
    die "native QMI IMSS wire gate did not pass exactly"

[ ! -e "$NEW_ROOT" ] || die "refusing to reuse integration root: $NEW_ROOT"
[ ! -e "$OUTPUT_DIR" ] || die "refusing to reuse output directory: $OUTPUT_DIR"
mkdir -p "$(dirname "$NEW_ROOT")" "$OUTPUT_DIR/integration-evidence"
cp -a "$BASE_ROOT" "$NEW_ROOT"
# Stage 1 carries the original Image-199 closed topology whose archive root is
# mode 0755. Builder cache roots may inherit a cooperative 0775 mode; normalize
# that single entry before adding the replacement payload. Stage 2 retains its
# separately recorded derived topology contract.
# @ref LLP 0157#17b-phone-call — rebuilds of the call lineage must not absorb
# host-cache directory mode drift into the boot artifact.
if [ "$RUNG17B_STAGE2_CALL_AUDIO" != "1" ]; then
    chmod 0755 "$NEW_ROOT"
fi
[ -x "$NEW_ROOT/drm-probe" ] || die "inherited DRM profiler is missing"
ln -s drm-probe "$NEW_ROOT/expose-drm-probe"

tmp_init_source="$(mktemp --suffix=.c)"
tmp_rmtfs_source="$(mktemp -d)"
tmp_pd_mapper_source="$(mktemp -d)"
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
    "-DEXPOSE_MODULE_LOAD_PASSES=$module_load_passes" \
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
    -o "$NEW_ROOT/expose-init" "$tmp_init_source"

"$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror \
    -DEXPOSE_ENABLE_PMSG_EVIDENCE=1 \
    -o "$NEW_ROOT/expose-tool" "$TOOL_SOURCE"
"$AARCH64_CC" -static -Os -s -Wall -Wextra \
    -I"$QRTR_SOURCE/include" \
    -o "$NEW_ROOT/expose-qrtr-lookup" \
    "$QRTR_SOURCE/src/lookup.c" \
    "$QRTR_SOURCE/lib/logging.c" \
    "$QRTR_SOURCE/lib/qmi.c" \
    "$QRTR_SOURCE/lib/qrtr.c"
qmi_cellular_cppflags=()
if [ -n "$RUNG17B_PUBLIC_TEST_DIAL" ]; then
    target_manifest_path="$(readlink -f "$RUNG17B_TARGET_MANIFEST")"
    case "$target_manifest_path" in
        "$REPO_ROOT"/*) ;;
        *) die "RUNG17B_TARGET_MANIFEST must be inside the repository" ;;
    esac
    require_file "$target_manifest_path"
    target_include_dir="$(mktemp -d)"
    python3 "$RUNG17B_TARGET_GENERATOR" \
        --input "$target_manifest_path" \
        --repo-root "$REPO_ROOT" \
        --require-call-ready \
        --output-header "$target_include_dir/expose-rung17b-target.generated.h" \
        --output-json "$OUTPUT_DIR/integration-evidence/expose-rung17b-target.json" \
        --output-sha256 "$OUTPUT_DIR/integration-evidence/expose-rung17b-target.sha256"
    python3 - "$OUTPUT_DIR/integration-evidence/expose-rung17b-target.json" \
        "$N_CLEAR_SERIAL" "$N_CLEAR_PRODUCT" "$N_CLEAR_MODEL" \
        "$N_CLEAR_BUILD" "$N_CLEAR_SLOT" "$N_CLEAR_FINGERPRINT" <<'PYEOF' || \
        die "rung-17b target is not the exact N-CLEAR image target"
import json
import sys

path, serial, product, model, build, slot, fingerprint = sys.argv[1:]
with open(path, "rb") as handle:
    manifest = json.load(handle)
identity = manifest["identity"]
expected = {
    "serial": serial,
    "product": product,
    "model": model,
    "build": build,
    "slot": slot,
    "fingerprint": fingerprint,
}
if any(identity.get(key) != value for key, value in expected.items()):
    raise SystemExit("cross-device target composition refused")
PYEOF
    install -m 0444 \
        "$OUTPUT_DIR/integration-evidence/expose-rung17b-target.json" \
        "$NEW_ROOT/expose-rung17b-target.json"
    qmi_cellular_cppflags+=(
        "-DEXPOSE_RUNG17B_PUBLIC_TEST_DIAL=\"$RUNG17B_PUBLIC_TEST_DIAL\""
        -DEXPOSE_RUNG17B_CALL_ENABLED=1
        "-I$target_include_dir"
    )
elif [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    if [ "$RUNG17B_IMS_DCM_DISCOVERY_CALL" = "1" ]; then
        qmi_cellular_cppflags+=(
            "-DEXPOSE_RUNG17B_PUBLIC_TEST_DIAL=\"$RUNG17B_DISCOVERY_DIAL_NUMBER\""
            -DEXPOSE_RUNG17B_DISCOVERY_DIAL=1
        )
        if [ "$RUNG17B_DISCOVERY_SMS" = "1" ]; then
            qmi_cellular_cppflags+=(
                -DEXPOSE_RUNG17B_DISCOVERY_SMS=1
                "-DEXPOSE_RUNG17B_SMS_PDU_HEX=\"$RUNG17B_SMS_PDU_HEX\""
            )
        fi
    else
        qmi_cellular_cppflags+=(
            '-DEXPOSE_RUNG17B_PUBLIC_TEST_DIAL="DIAGNOSTIC-NO-DIAL"'
        )
    fi
    qmi_cellular_cppflags+=(
        -DEXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY=1
        -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS=1
        -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED=1
        -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS=1
    )
    if [ "$RUNG17B_IMS_DCM_DISCOVERY" = "1" ]; then
        # Non-fixed-window bootstrap: active IMSA registration polling, the
        # post-registering DFS socket handshake, and the registration/voice
        # readiness observer, plus the native IMS DCM responder child.
        qmi_cellular_cppflags+=(
            -DEXPOSE_RUNG17B_IMS_DCM_SERVER=1
            -DEXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS=90
            -DEXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US=1000000
        )
    elif [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" ]; then
        qmi_cellular_cppflags+=(
            -DEXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT=1
            -DEXPOSE_RUNG17B_IMSA_PRE_SOCKET_ATTEMPTS=60
            -DEXPOSE_RUNG17B_IMSA_PRE_SOCKET_INTERVAL_US=1000000
        )
        case "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" in
            reserve)
                qmi_cellular_cppflags+=(
                    -DEXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_RESERVE=1
                )
                ;;
            send)
                qmi_cellular_cppflags+=(
                    -DEXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_SEND_ONCE=1
                )
                ;;
        esac
    else
        qmi_cellular_cppflags+=(
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_AUTO_REGISTER_PACKAGE=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_TAIL_RESERVE24=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_PRE_WINDOW_ENTRY_BLOCKER=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_PACKAGE=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_RESERVE_LATE_RS_ONCE=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_PACKAGE=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_CLOSE_AT_CUTOFF=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_PACKAGE=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_REJECTION_CLASS_PROJECTION=1
        )
        if [ "$RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY" = "1" ]; then
            qmi_cellular_cppflags+=(
                -DEXPOSE_RUNG17B_DIAGNOSTIC_WMS_TRANSPORT_QUERY=1
            )
        fi
        case "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" in
            reserve-second-same-owner-ims-wds-start)
                qmi_cellular_cppflags+=(
                    -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_RESERVE=1
                )
                ;;
            send-second-same-owner-ims-wds-start-once)
                qmi_cellular_cppflags+=(
                    -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_SEND_ONCE=1
                )
                ;;
        esac
    fi
fi
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    # @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
    # — prove the fixed no-send liveness and close-at-cutoff owner branches,
    # plus the selected second-Start arm, on the production TU before linking.
    qmi_cellular_preprocessed="$tmp_lifecycle_dir/expose-qmi-cellular.i"
    qmi_cellular_object="$tmp_lifecycle_dir/expose-qmi-cellular.o"
    qmi_cellular_selector_proof_object="$tmp_lifecycle_dir/expose-qmi-cellular-selector-proof.o"
    "$AARCH64_CC" -E -P -Os -Wall -Wextra -Werror \
        "${qmi_cellular_cppflags[@]}" \
        -o "$qmi_cellular_preprocessed" "$QMI_CELLULAR_SOURCE"
    if [ "$RUNG17B_IMS_DCM_DISCOVERY" = "1" ]; then
        python3 -B -I -S - "$qmi_cellular_preprocessed" <<'PYEOF' || \
            die "IMS DCM discovery preprocessing changed"
import sys

with open(sys.argv[1], "rb") as handle:
    preprocessed = handle.read()
required = (
    b"run_ims_dcm_server",
    b"start_ims_dcm_server",
    b"stop_ims_dcm_server",
    b"wait_imsa_registration_started",
    b"prepare_dfs_socket_queries",
    b"query_imsa_voice_ready",
)
import os
if os.environ.get("RUNG17B_DISCOVERY_SMS") == "1":
    if b"run_discovery_sms" not in preprocessed or \
            b"sms phase=raw-send" not in preprocessed or \
            b"voice_dial_authorization_receive" not in preprocessed:
        raise SystemExit(1)
elif os.environ.get("RUNG17B_IMS_DCM_DISCOVERY_CALL") == "1":
    required += (
        b"voice_dial_authorization_receive",
        b"skipped-discovery-no-audio-graph",
        b"skipped-discovery-dial",
    )
    if b"compile-time-disabled diagnostic_bootstrap_only=1" in preprocessed:
        raise SystemExit(1)
else:
    if b"EXPOSE_RUNG17B_DIAL_READY_V1" in preprocessed and \
            b"compile-time-disabled diagnostic_bootstrap_only=1" not in preprocessed:
        raise SystemExit(1)
forbidden = (
    b"run_imsa_pre_window",
    b"run_imss_registration_enable_experiment",
    b"run_ims_wds_second_start_slot5_action",
    b"bootstrap_wms_transport_registration",
)
if any(needle not in preprocessed for needle in required) or \
        any(needle in preprocessed for needle in forbidden):
    raise SystemExit(1)
PYEOF
        "$AARCH64_CC" -static -c -Os -Wall -Wextra -Werror \
            "${qmi_cellular_cppflags[@]}" \
            -o "$qmi_cellular_object" "$QMI_CELLULAR_SOURCE"
        "$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror \
            "${qmi_cellular_cppflags[@]}" \
            -o "$NEW_ROOT/expose-qmi-cellular" "$QMI_CELLULAR_SOURCE"
    elif [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" ]; then
        python3 -B -I -S - "$qmi_cellular_preprocessed" \
            "$QMI_CELLULAR_SOURCE" "$QMI_IMSS_WIRE" \
            "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" <<'PYEOF' || \
            die "production IMSS enable-edge preprocessing changed"
import sys

preprocessed_path, source_path, wire_path, arm = sys.argv[1:]
with open(preprocessed_path, "rb") as handle:
    preprocessed = handle.read()
with open(source_path, "rb") as handle:
    source = handle.read()
with open(wire_path, "rb") as handle:
    wire = handle.read()

required = (
    b"run_imss_registration_enable_experiment",
    b"query_imss_registration_enabled",
    b"wait_imsa_registration_started",
    b"query_imsa_voice_ready",
    b"imss_registration_enable_status",
)
forbidden = (
    b"run_imsa_pre_window",
    b"run_nas_auto_register_package",
    b"run_nas_auto_register_readiness_tail",
    b"run_ims_wds_second_start_slot5_action",
    b"bootstrap_wms_transport_registration",
    b"return (int)sendmsg(",
)
if any(needle not in preprocessed for needle in required) or \
        any(needle in preprocessed for needle in forbidden):
    raise SystemExit(1)
if arm == "reserve":
    if (b"reserve_imss_registration_enable_transaction" not in
            preprocessed or
            b"result=reserved set_requests=0 transactions_reserved=1" not in
            preprocessed or
            b"arm=send phase=set message=0x008f requested=1 status=0" in
            preprocessed):
        raise SystemExit(1)
elif arm == "send":
    if (b"arm=send phase=set message=0x008f requested=1 status=0" not in
            preprocessed or
            b"reserve_imss_registration_enable_transaction" in
            preprocessed or
            b"result=reserved set_requests=0 transactions_reserved=1" in
            preprocessed):
        raise SystemExit(1)
else:
    raise SystemExit(1)
if (source.count(b"EXPOSE_RUNG17B_IMSS_REGISTRATION_ENABLE_EXPERIMENT") < 4 or
        wire.count(b"enabled != 1u") != 1 or
        wire.count(b"EXPOSE_QMI_IMSS_SET_SERVICE_ENABLED_TLV") != 2 or
        b"request[3] = enabled" not in wire):
    raise SystemExit(1)
PYEOF
        "$AARCH64_CC" -static -c -Os -Wall -Wextra -Werror \
            "${qmi_cellular_cppflags[@]}" \
            -o "$qmi_cellular_object" "$QMI_CELLULAR_SOURCE"
        "$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror \
            "${qmi_cellular_cppflags[@]}" \
            -o "$NEW_ROOT/expose-qmi-cellular" "$QMI_CELLULAR_SOURCE"
    else
    python3 -B -I -S - "$qmi_cellular_preprocessed" \
        "$QMI_CELLULAR_SOURCE" \
        "$QMI_WDS_WIRE" \
        "$RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY" \
        "$RUNG17B_DIAGNOSTIC_NAS_OWNER_LIFETIME_STRATEGY" \
        "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" <<'PYEOF' || \
        die "production QMI liveness/owner/second-Start preprocessing changed"
import sys

(preprocessed_path, source_path, wire_path, liveness_strategy, owner_strategy,
 second_start_strategy) = sys.argv[1:]
with open(preprocessed_path, "rb") as handle:
    source = handle.read()
with open(source_path, "rb") as handle:
    source_input = handle.read()
with open(wire_path, "rb") as handle:
    wire_input = handle.read()
liveness_counts = (
    source.count(b"send_ims_link_liveness_router_solicitation"),
    source.count(b"expose_qmi_ims_link_liveness_send_exact_packet_once"),
    source.count(b"return (int)sendmsg("),
)
owner_needles = (
    b"close_nas_owner_at_cutoff_once",
    b"retain_nas_owner_through_continuity",
    b"release_retained_nas_owner_after_continuity_once",
)
owner_counts = tuple(source.count(needle) for needle in owner_needles)
second_start_needles = (
    b"run_ims_wds_second_start_slot5_action",
    b"pump_ims_wds_second_start_action_window",
    b"reserve_ims_wds_second_start_transaction",
    b"build_ims_wds_second_start_request",
    b"send_ims_wds_second_start_request_once",
    b"expose_qmi_ims_wds_second_start_request_is_exact",
)
second_start_counts = tuple(
    source.count(needle) for needle in second_start_needles
)
rejection_class_names = (
    b'"not-applicable"',
    b'"canonical-no-effect"',
    b'"canonical-other-error"',
    b'"noncanonical-rejected-pair"',
)
invalid_report_lines = tuple(
    line for line in source_input.splitlines()
    if b'printf("ims_wds_second_start phase=invalid ' in line
)
expected_liveness = {"reserve-late-ims-rs-once": (0, 0, 0)}
expected_owner = {
    "close-nas-owner-at-cutoff": (2, 0, 0),
    "retain-nas-owner-through-continuity": (0, 2, 2),
}
expected_second_start = {
    "reserve-second-same-owner-ims-wds-start": (2, 2, 2, 0, 0, 1),
    "send-second-same-owner-ims-wds-start-once": (2, 2, 0, 2, 2, 3),
}
if source_input.count(b"return (int)sendmsg(") != 1 or \
        tuple(source_input.count(needle) for needle in owner_needles) \
        != (2, 2, 2) or \
        liveness_counts != expected_liveness.get(liveness_strategy) or \
        owner_counts != expected_owner.get(owner_strategy) or \
        second_start_counts != expected_second_start.get(
            second_start_strategy
        ) or \
        tuple(source.count(name) for name in rejection_class_names) != \
            (1, 1, 1, 1) or \
        source.count(
            b"expose_qmi_ims_wds_second_start_classify_rejection"
        ) != 2 or \
        source.count(
            b"failed_check=%s rejection_class=%s second_start_status=%u"
        ) != 1 or \
        len(invalid_report_lines) != 1 or \
        any(token in invalid_report_lines[0] for token in (
            b"qmi_result=", b"qmi_error=", b"result_value=",
            b"error_value=", b"handle=", b"packet=",
        )) or \
        wire_input.count(
            b"expose_qmi_ims_wds_second_start_classify_rejection"
        ) != 2:
    raise SystemExit(1)
PYEOF
    "$AARCH64_CC" -static -c -Os -Wall -Wextra -Werror \
        "${qmi_cellular_cppflags[@]}" \
        -o "$qmi_cellular_object" "$QMI_CELLULAR_SOURCE"
    qmi_cellular_sendmsg_undefined_count="$(
        "$AARCH64_NM" -u "$qmi_cellular_object" |
            awk '$NF == "sendmsg" { count++ } END { print count + 0 }'
    )"
    case "$RUNG17B_DIAGNOSTIC_IMS_LINK_LIVENESS_STRATEGY:$qmi_cellular_sendmsg_undefined_count" in
        reserve-late-ims-rs-once:0) ;;
        *) die "production QMI liveness sendmsg object contract changed" ;;
    esac
    # Keep the selected static helpers visible in a separate selector-proof
    # object; the optimized object above and production link below stay exact.
    "$AARCH64_CC" -static -c -Os -fno-inline -Wall -Wextra -Werror \
        "${qmi_cellular_cppflags[@]}" \
        -o "$qmi_cellular_selector_proof_object" "$QMI_CELLULAR_SOURCE"
    qmi_cellular_nm="$tmp_lifecycle_dir/expose-qmi-cellular.nm"
    "$AARCH64_NM" -a "$qmi_cellular_selector_proof_object" >"$qmi_cellular_nm"
    python3 -B -I -S - "$qmi_cellular_nm" \
        "$RUNG17B_DIAGNOSTIC_IMS_WDS_SECOND_START_STRATEGY" <<'PYEOF' || \
        die "production QMI second-Start selector-proof object contract changed"
import sys

nm_path, strategy = sys.argv[1:]
with open(nm_path, "r", encoding="ascii") as handle:
    names = tuple(
        line.split()[-1] for line in handle if line.split()
    )

def matches(needle):
    return tuple(name for name in names if name == needle or name.startswith(
        needle + "."
    ))

for common in (
    "run_ims_wds_second_start_slot5_action",
    "pump_ims_wds_second_start_action_window",
):
    if len(matches(common)) != 1:
        raise SystemExit(1)
arm_symbols = (
    matches("reserve_ims_wds_second_start_transaction"),
    matches("build_ims_wds_second_start_request"),
    matches("send_ims_wds_second_start_request_once"),
    matches("expose_qmi_ims_wds_second_start_request_is_exact"),
)
expected_arm_symbols = {
    "reserve-second-same-owner-ims-wds-start": (1, 0, 0, 0),
    "send-second-same-owner-ims-wds-start-once": (0, 1, 1, 1),
}
if tuple(len(symbols) for symbols in arm_symbols) != \
        expected_arm_symbols.get(strategy):
    raise SystemExit(1)
PYEOF
    "$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror \
        "${qmi_cellular_cppflags[@]}" \
        -o "$NEW_ROOT/expose-qmi-cellular" "$QMI_CELLULAR_SOURCE"
    fi
else
    "$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror \
        "${qmi_cellular_cppflags[@]}" \
        -o "$NEW_ROOT/expose-qmi-cellular" "$QMI_CELLULAR_SOURCE"
fi
"$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror \
    -DEXPOSE_RUNG17_CELLULAR=1 \
    -o "$NEW_ROOT/expose-rung17-cellular-fetch-input" "$FETCH_SOURCE"
install -m 0755 "$EXACT_HOST" "$NEW_ROOT/expose-exact-native-host-gate"
git -C "$PD_MAPPER_SOURCE" archive "$PD_MAPPER_SOURCE_COMMIT" |
    tar -x -C "$tmp_pd_mapper_source"
patch --fuzz=0 --batch --forward -d "$tmp_pd_mapper_source" -p1 <"$PD_MAPPER_PATCH"
# @ref LLP 0157#17b-phone-call — matched diagnostics must not acquire
# experiment-irrelevant bytes from the builder's random extraction path.
"$AARCH64_CC" -static -Os -s -Wall -Wextra \
    "-ffile-prefix-map=$tmp_pd_mapper_source=/expose-build/pd-mapper" \
    -I"$QRTR_SOURCE/include" -I"$tmp_pd_mapper_source" \
    -o "$NEW_ROOT/expose-pd-mapper" \
    "$tmp_pd_mapper_source/pd-mapper.c" \
    "$tmp_pd_mapper_source/assoc.c" \
    "$tmp_pd_mapper_source/json.c" \
    "$tmp_pd_mapper_source/servreg_loc.c" \
    "$QRTR_SOURCE/lib/logging.c" \
    "$QRTR_SOURCE/lib/qmi.c" \
    "$QRTR_SOURCE/lib/qrtr.c"
"$AARCH64_CC" -static -Os -s -Wall -Wextra \
    -I"$QRTR_SOURCE/include" -I"$TQFTPSERV_SOURCE" \
    -o "$NEW_ROOT/expose-tqftpserv" \
    "$TQFTPSERV_SOURCE/translate.c" \
    "$TQFTPSERV_SOURCE/tqftpserv.c" \
    "$QRTR_SOURCE/lib/logging.c" \
    "$QRTR_SOURCE/lib/qmi.c" \
    "$QRTR_SOURCE/lib/qrtr.c"
git -C "$RMTFS_SOURCE" archive "$RMTFS_SOURCE_COMMIT" |
    tar -x -C "$tmp_rmtfs_source"
patch --fuzz=0 --batch --forward -d "$tmp_rmtfs_source" -p1 <"$RMTFS_PATCH"
"$AARCH64_CC" -static -Os -s -Wall -Wextra -DANDROID \
    -I"$QRTR_SOURCE/include" -I"$tmp_rmtfs_source" \
    -o "$NEW_ROOT/expose-rmtfs" \
    "$tmp_rmtfs_source/qmi_rmtfs.c" \
    "$tmp_rmtfs_source/rmtfs.c" \
    "$tmp_rmtfs_source/rproc.c" \
    "$tmp_rmtfs_source/sharedmem.c" \
    "$tmp_rmtfs_source/storage.c" \
    "$tmp_rmtfs_source/util.c" \
    "$QRTR_SOURCE/lib/logging.c" \
    "$QRTR_SOURCE/lib/qmi.c" \
    "$QRTR_SOURCE/lib/qrtr.c" \
    -lpthread
install -m 0644 "$tmp_rmtfs_source/LICENSE" "$NEW_ROOT/expose-rmtfs.LICENSE"
install -m 0644 "$PD_MAPPER_SOURCE/LICENSE" "$NEW_ROOT/expose-pd-mapper.LICENSE"
install -m 0644 "$TQFTPSERV_SOURCE/LICENSE" "$NEW_ROOT/expose-tqftpserv.LICENSE"
mkdir -p "$NEW_ROOT/var/lib"
install -m 0644 "$PAYLOAD" "$NEW_ROOT/expose-rc"
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    install -m 0755 "$STAGE2_AUDIO_BINARIES/expose-agm-call-audio" \
        "$NEW_ROOT/expose-agm-call-audio"
    install -m 0755 "$STAGE2_AUDIO_BINARIES/expose-open-adsprpcd" \
        "$NEW_ROOT/expose-open-adsprpcd"
    mkdir -p "$NEW_ROOT/expose-acdbdata" "$NEW_ROOT/lib/firmware" \
        "$NEW_ROOT/expose-extra-modules" "$NEW_ROOT/vendor"
    install -m 0444 "$ACDB_SOURCE_DIR/QRD_kera_acdb_cal.acdb" \
        "$NEW_ROOT/expose-acdbdata/QRD_kera_acdb_cal.acdb"
    install -m 0444 "$ACDB_SOURCE_DIR/QRD_kera_workspaceFileXml.qwsp" \
        "$NEW_ROOT/expose-acdbdata/QRD_kera_workspaceFileXml.qwsp"
    cp -a "$AUDIO_STAGE/adsp-fw/." "$NEW_ROOT/lib/firmware/"
    install -m 0444 "$AW882XX_ACF_SOURCE" \
        "$NEW_ROOT/lib/firmware/aw882xx_acf.bin"
    install -m 0644 "$AUDIO_STAGE/modules/qti-fixed-regulator.ko" \
        "$NEW_ROOT/expose-extra-modules/qti-fixed-regulator.ko"
    # The retained diagnostic AGM binary makes card-parser support fail closed
    # by requiring both configured card-definition paths to remain absent.
    [ ! -e "$NEW_ROOT/expose-card-defs.xml" ] &&
        [ ! -e "$NEW_ROOT/expose-card-defs-native.xml" ] ||
        die "the prebuilt Stage-2 AGM binary requires card definitions absent"
fi

# qcom_q6v5_pas has a device-link supplier on soc:qcom,smp2p-modem. These two
# bytes are identical to N-CLEAR's installed 2601281407 vendor_dlkm manifest,
# even though the recoverable source copies came from the retained archive.
install -m 0644 "$SMP2P_STAGE/smp2p.ko" "$NEW_ROOT/lib/modules/smp2p.ko"
install -m 0644 "$SMP2P_STAGE/smp2p_sleepstate.ko" \
    "$NEW_ROOT/lib/modules/smp2p_sleepstate.ko"
install -m 0644 "$SMP2P_STAGE/qrtr-smd.ko" "$NEW_ROOT/lib/modules/qrtr-smd.ko"
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    install -m 0644 "$AUDIO_STAGE/modules/smp2p.ko" \
        "$NEW_ROOT/lib/modules/smp2p.ko"
    install -m 0644 "$AUDIO_STAGE/modules/smp2p_sleepstate.ko" \
        "$NEW_ROOT/lib/modules/smp2p_sleepstate.ko"
    for audio_module in "${AUDIO_DLKM_APPEND[@]}"; do
        install -m 0644 "$AUDIO_STAGE/modules/$audio_module" \
            "$NEW_ROOT/lib/modules/$audio_module"
    done
    install -m 0644 "$FASTRPC_KERNEL_MODULE_SOURCE" \
        "$NEW_ROOT/lib/modules/frpc-adsprpc.ko"
fi
grep -Fqx 'qcom_q6v5.ko' "$NEW_ROOT/expose-modules.load" ||
    die "the inherited closure no longer contains qcom_q6v5.ko"
awk '
    $1 == "qcom_q6v5.ko" && !done {
        print "qrtr-smd.ko"
        print "smp2p.ko"
        print "smp2p_sleepstate.ko"
        done = 1
    }
    { print }
' "$NEW_ROOT/expose-modules.load" >"$NEW_ROOT/expose-modules.load.new"
mv "$NEW_ROOT/expose-modules.load.new" "$NEW_ROOT/expose-modules.load"
expected_module_rows=174
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    # Preserve the acoustically proven rung-11 vendor order. Repeated entries
    # are intentional: the multi-pass loader treats already-loaded modules as
    # resolved while preserving the vendor AudioReach dependency sequence.
    printf '%s\n' frpc-adsprpc.ko "${AUDIO_DLKM_APPEND[@]}" \
        >>"$NEW_ROOT/expose-modules.load"
    expected_module_rows=$((expected_module_rows + 1 + ${#AUDIO_DLKM_APPEND[@]}))
fi

stage0_executables=(
    "$NEW_ROOT/expose-init" "$NEW_ROOT/expose-tool"
    "$NEW_ROOT/expose-qrtr-lookup" "$NEW_ROOT/expose-qmi-cellular"
    "$NEW_ROOT/expose-rung17-cellular-fetch-input"
    "$NEW_ROOT/expose-exact-native-host-gate"
    "$NEW_ROOT/expose-pd-mapper" "$NEW_ROOT/expose-tqftpserv"
    "$NEW_ROOT/expose-rmtfs"
)
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    stage0_executables+=(
        "$NEW_ROOT/expose-open-adsprpcd"
        "$NEW_ROOT/expose-agm-call-audio"
    )
fi
file "${stage0_executables[@]}" |
    grep -c 'ARM aarch64.*statically linked' |
    grep -qx "${#stage0_executables[@]}" ||
    die "one or more stage0 executables are not static aarch64"
[ "$(wc -l <"$NEW_ROOT/expose-modules.load")" -eq "$expected_module_rows" ] ||
    die "extended module closure is not exactly $expected_module_rows rows"
smp2p_line="$(grep -nFx smp2p.ko "$NEW_ROOT/expose-modules.load" | cut -d: -f1)"
q6v5_line="$(grep -nFx qcom_q6v5.ko "$NEW_ROOT/expose-modules.load" | cut -d: -f1)"
[ "$smp2p_line" -lt "$q6v5_line" ] || die "smp2p.ko must precede qcom_q6v5.ko"
grep -Eq '^CONFIG_INPUT_UINPUT=y$' "$BASE_KERNEL_OUT/.config" ||
    die "known-good kernel no longer has built-in uinput"

module_list_sha256="$(sha256sum "$NEW_ROOT/expose-modules.load" | awk '{ print $1 }')"
qrtr_binary_sha256="$(sha256sum "$NEW_ROOT/expose-qrtr-lookup" | awk '{ print $1 }')"
qmi_cellular_binary_sha256="$(sha256sum "$NEW_ROOT/expose-qmi-cellular" | awk '{ print $1 }')"
cellular_fetch_binary_sha256="$(sha256sum "$NEW_ROOT/expose-rung17-cellular-fetch-input" | awk '{ print $1 }')"
rmtfs_binary_sha256="$(sha256sum "$NEW_ROOT/expose-rmtfs" | awk '{ print $1 }')"
pd_mapper_binary_sha256="$(sha256sum "$NEW_ROOT/expose-pd-mapper" | awk '{ print $1 }')"
tqftpserv_binary_sha256="$(sha256sum "$NEW_ROOT/expose-tqftpserv" | awk '{ print $1 }')"
{
    if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
        if [ "$RUNG17B_DISCOVERY_SMS" = "1" ]; then
            echo "variant=nclear-rung17b-ims-dcm-discovery-sms-diagnostic"
            echo "discovery_sms=compiled-gsm-submit-pdu-attended-peer"
            echo "discovery_sms_pdu_bytes=$(( ${#RUNG17B_SMS_PDU_HEX} / 2 ))"
            echo "discovery_sms_authorization=$RUNG17B_DISCOVERY_SMS_AUTHORIZATION"
        elif [ "$RUNG17B_IMS_DCM_DISCOVERY_CALL" = "1" ]; then
            if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
                echo "variant=nclear-rung17b-ims-dcm-discovery-call-audio-stage2-diagnostic"
            else
                echo "variant=nclear-rung17b-ims-dcm-discovery-call-diagnostic"
            fi
            echo "discovery_dial=compiled-e164-attended-peer"
            echo "discovery_dial_digits=$(( ${#RUNG17B_DISCOVERY_DIAL_NUMBER} - 1 ))"
            echo "discovery_dial_authorization=$RUNG17B_DISCOVERY_DIAL_AUTHORIZATION"
            echo "wds_profile_resolution=runtime-get-profile-list-plus-settings"
            echo "wds_profile_subscription=1"
            echo "wds_profile_expected_apns=ims,fast.t-mobile.com"
            echo "wds_profile_missing_policy=fail-closed-bounded-table-dump"
            echo "wds_profile_mutation=compile-time-excluded"
            echo "wds_admin_apn=linkloca"
            echo "wds_admin_profile_policy=apn-only-no-profile-tlv"
            echo "wds_admin_wire_oracle=20260823T055145Z"
            if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
                echo "discovery_dial_audio_graph=open-audioreach-agm-mmode1-diagnostic"
                echo "discovery_dial_audio_supervision=joint-qmi-agm"
                echo "discovery_dial_audio_card_defs=absent-by-prebuilt-binary-contract"
                echo "agm_call_audio_sha256=$AGM_CALL_AUDIO_SHA256"
                echo "open_fastrpc_audio_sha256=$OPEN_FASTRPC_AUDIO_SHA256"
                echo "acdb_cal_sha256=$ACDB_CAL_SHA256"
                echo "acdb_qwsp_sha256=$ACDB_QWSP_SHA256"
                echo "aw882xx_acf_sha256=$AW882XX_ACF_SHA256"
                echo "fastrpc_kernel_module_sha256=$FASTRPC_KERNEL_MODULE_SHA256"
            else
                echo "discovery_dial_audio_graph=absent"
            fi
            echo "discovery_dial_incoming_leg=skipped"
        elif [ "$RUNG17B_IMS_DCM_DISCOVERY" = "1" ]; then
            echo "variant=nclear-rung17b-ims-dcm-discovery-no-dial-diagnostic"
            echo "ims_dcm_service=770"
            echo "ims_dcm_instance=1"
            echo "ims_dcm_pdp_id=0x15"
            echo "ims_dcm_contract=stock-oracle-20260822T052345Z-link-addr-ack-service-enable-ack-pdp-activate-response-and-indication-v1"
        elif [ -n "$RUNG17B_IMSS_REGISTRATION_ENABLE_ARM" ]; then
            echo "variant=nclear-rung17b-imss-registration-enable-no-dial-diagnostic"
        else
            echo "variant=nclear-rung17b-ims-bootstrap-no-dial-diagnostic"
        fi
        emit_diagnostic_contract
        echo "builtin_initramfs_mtime_epoch=$INITRAMFS_MTIME_EPOCH"
        if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
            echo "builtin_initramfs_contract=stage2-diagnostic-derived-and-recorded-by-kernel-builder"
        else
            echo "builtin_initramfs_entry_count=$INITRAMFS_ENTRY_COUNT"
            echo "builtin_initramfs_regular_file_count=$INITRAMFS_REGULAR_FILE_COUNT"
            echo "builtin_initramfs_topology_sha256=$INITRAMFS_TOPOLOGY_SHA256"
        fi
    else
        echo "variant=nclear-rung17-cellular-visible-data"
    fi
    echo "repo_commit=$(git -C "$REPO_ROOT" rev-parse HEAD)"
    echo "builder_sha256=$(sha256sum "$0" | awk '{ print $1 }')"
    echo "qmi_cellular_source_sha256=$(sha256sum "$QMI_CELLULAR_SOURCE" | awk '{ print $1 }')"
    echo "qmi_wds_wire_sha256=$(sha256sum "$QMI_WDS_WIRE" | awk '{ print $1 }')"
    echo "qmi_wds_wire_test_sha256=$(sha256sum "$QMI_WDS_WIRE_TEST" | awk '{ print $1 }')"
    echo "qmi_imss_wire_sha256=$(sha256sum "$QMI_IMSS_WIRE" | awk '{ print $1 }')"
    echo "qmi_imss_wire_test_sha256=$(sha256sum "$QMI_IMSS_WIRE_TEST" | awk '{ print $1 }')"
    echo "payload_sha256=$(sha256sum "$PAYLOAD" | awk '{ print $1 }')"
    echo "base_kernel_commit=$BASE_KERNEL_COMMIT"
    echo "qrtr_source_commit=$QRTR_SOURCE_COMMIT"
    echo "qrtr_binary_sha256=$qrtr_binary_sha256"
    echo "qmi_cellular_binary_sha256=$qmi_cellular_binary_sha256"
    if [ -n "$RUNG17B_PUBLIC_TEST_DIAL" ]; then
        echo "rung17b_public_test_dial=enabled"
        echo "rung17b_public_test_target=public-automated-service"
        echo "rung17b_target_manifest_sha256=$(sha256sum "$target_manifest_path" | awk '{ print $1 }')"
        echo "rung17b_target_generator_sha256=$(sha256sum "$RUNG17B_TARGET_GENERATOR" | awk '{ print $1 }')"
        echo "rung17b_target_header_sha256=$(sha256sum "$target_include_dir/expose-rung17b-target.generated.h" | awk '{ print $1 }')"
    elif [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
        echo "rung17b_public_test_dial=compile-time-disabled"
        echo "rung17b_call_ready_target=absent-by-design"
    else
        echo "rung17b_public_test_dial=disabled"
    fi
    echo "cellular_fetch_binary_sha256=$cellular_fetch_binary_sha256"
    echo "exact_host_sha256=$EXACT_HOST_SHA256"
    echo "rmtfs_source_commit=$RMTFS_SOURCE_COMMIT"
    echo "rmtfs_patch_sha256=$(sha256sum "$RMTFS_PATCH" | awk '{ print $1 }')"
    echo "rmtfs_binary_sha256=$rmtfs_binary_sha256"
    echo "pd_mapper_source_commit=$PD_MAPPER_SOURCE_COMMIT"
    echo "pd_mapper_patch_sha256=$(sha256sum "$PD_MAPPER_PATCH" | awk '{ print $1 }')"
    echo "pd_mapper_binary_sha256=$pd_mapper_binary_sha256"
    echo "tqftpserv_source_commit=$TQFTPSERV_SOURCE_COMMIT"
    echo "tqftpserv_binary_sha256=$tqftpserv_binary_sha256"
    if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
        echo "module_delta_from_base=modem-transport-plus-proven-rung11-audio-union"
        echo "module_load_ordered_count=$expected_module_rows"
        echo "module_load_passes=$module_load_passes"
        echo "audio_stage_manifest_sha256=$(sha256sum "$AUDIO_STAGE/stage.sha256" | awk '{ print $1 }')"
    else
        echo "module_delta_from_base=qrtr-smd.ko+smp2p.ko+smp2p_sleepstate.ko"
    fi
    echo "runtime_installed_module=msm_sharedmem.ko"
    echo "runtime_vendor_dlkm_offset=7610564608"
    echo "runtime_vendor_dlkm_size=57991168"
    echo "smp2p_sha256=$SMP2P_SHA256"
    echo "smp2p_sleepstate_sha256=$SMP2P_SLEEPSTATE_SHA256"
    echo "qrtr_smd_sha256=$QRTR_SMD_SHA256"
    echo "module_delta_provenance=byte-identical-to-2601281407-manifest"
    if [ -n "$QMI_TRACE_PATCH" ]; then
        echo "qmi_trace_patch_sha256=$(sha256sum "$QMI_TRACE_PATCH" | awk '{ print $1 }')"
    fi
    if [ "$RUNG17B_IMS_DIAGNOSTIC" != "1" ]; then
        echo "socket_route_constraint=SO_BINDTODEVICE:rmnet_data2"
        echo "wifi_interface_required=absent"
        echo "request_endpoint=http://postman-echo.com/get"
        echo "request_validation=query+headers+nonce+sequence"
        echo "visible_mapping=echoed_sequence_N_to_exact_counter_Count_N"
        echo "claim_target=rung17-cellular-changing-value-after-physical-proof"
    fi
} >"$OUTPUT_DIR/integration-evidence/rung17-build-identity.txt"
sha256sum \
    "$BASE_ARTIFACT/boot.img" \
    "$BASE_ROOT/expose-init" \
    "$BASE_ROOT/expose-modules.load" \
    "$NEW_ROOT/expose-init" \
    "$NEW_ROOT/expose-tool" \
    "$NEW_ROOT/expose-qrtr-lookup" \
    "$NEW_ROOT/expose-qmi-cellular" \
    "$NEW_ROOT/expose-rung17-cellular-fetch-input" \
    "$NEW_ROOT/expose-exact-native-host-gate" \
    "$NEW_ROOT/expose-pd-mapper" \
    "$NEW_ROOT/expose-pd-mapper.LICENSE" \
    "$NEW_ROOT/expose-tqftpserv" \
    "$NEW_ROOT/expose-tqftpserv.LICENSE" \
    "$NEW_ROOT/expose-rmtfs" \
    "$NEW_ROOT/expose-rmtfs.LICENSE" \
    "$NEW_ROOT/lib/modules/smp2p.ko" \
    "$NEW_ROOT/lib/modules/smp2p_sleepstate.ko" \
    "$NEW_ROOT/lib/modules/qrtr-smd.ko" \
    "$EXACT_MODULE_MANIFEST" \
    "$TRUSTED_KEY" \
    "$RMTFS_PATCH" \
    "$PD_MAPPER_PATCH" \
    "$SSR_BRIDGE_PATCH" \
    "$0" \
    "$KERNEL_BUILD_SCRIPT" \
    "$STAGE0_COMMANDS" \
    "$STAGE0_VALIDATE" \
    "$STAGE0_CDISPATCH" \
    "$STAGE0_GEN_REGISTRY" \
    "$STAGE0_LIFECYCLE_TEST" \
    "$QMI_PDC_WIRE_TEST" \
    "$QMI_IMSS_WIRE_TEST" \
    "$QMI_WDS_WIRE_TEST" \
    "$TOOL_SOURCE" \
    "$SND_SPEAKER_CONTROLS" \
    "$SND_AGMPLAY" \
    "$SND_AGM_DEVNODES" \
    "$FETCH_SOURCE" \
    "$QMI_CELLULAR_SOURCE" \
    "$QMI_PDC_WIRE" \
    "$QMI_IMSS_WIRE" \
    "$QMI_VOICE_WIRE" \
    "$QMI_WDS_WIRE" \
    "$RUNG17B_DATA_WIRE" \
    "$RUNG17B_PEER_WIRE" \
    "$RUNG17B_TARGET_RUNTIME" \
    "$RUNG17B_TARGET_GENERATOR" \
    "$PAYLOAD" \
    >"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    sha256sum \
        "$AUDIO_STAGE/stage.sha256" \
        "$STAGE2_AUDIO_BINARIES/expose-agm-call-audio" \
        "$STAGE2_AUDIO_BINARIES/expose-open-adsprpcd" \
        "$ACDB_SOURCE_DIR/QRD_kera_acdb_cal.acdb" \
        "$ACDB_SOURCE_DIR/QRD_kera_workspaceFileXml.qwsp" \
        "$AW882XX_ACF_SOURCE" \
        "$FASTRPC_KERNEL_MODULE_SOURCE" \
        "$NEW_ROOT/expose-modules.load" \
        >>"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
fi
if [ -n "$RUNG17B_PUBLIC_TEST_DIAL" ]; then
    sha256sum \
        "$NEW_ROOT/expose-rung17b-target.json" \
        "$target_include_dir/expose-rung17b-target.generated.h" \
        >>"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
fi
if [ -n "$QMI_TRACE_PATCH" ]; then
    sha256sum "$QMI_TRACE_PATCH" >>"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
fi
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    sha256sum "${module_signing_cert_files[@]}" \
        >>"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
fi
integration_manifest_sha256="$(
    sha256sum "$OUTPUT_DIR/integration-evidence/integration-inputs.sha256" |
        awk '{ print $1 }'
)"

module_archive_build="acm-163-base-plus-exact-2601281407-modem-transport"
if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    module_archive_build="acm-163-base-plus-exact-2601281407-modem-transport-and-rung11-audio-union"
fi

jq -cn \
    --arg artifact_name "${OUTPUT_LABEL}-noncredit-diagnostic" \
    --arg manifest_sha256 "$integration_manifest_sha256" \
    --arg module_manifest_sha256 "$module_list_sha256" \
    --arg module_archive_build "$module_archive_build" \
    --argjson module_load_ordered_count "$expected_module_rows" \
    '{
        archive_installed_build_relation: "mismatch-acknowledged",
        artifact_name: $artifact_name,
        image_class: "noncredit-diagnostic",
        installed_build: "2601281407",
        llp_0137_item_12_qualified: false,
        llp_0147_developer_pixel_proof: false,
        llp_0151_credit: false,
        manifest_sha256: $manifest_sha256,
        module_archive_build: $module_archive_build,
        module_load_force: false,
        module_load_manifest_sha256: $module_manifest_sha256,
        module_load_ordered_count: $module_load_ordered_count,
        module_sig_protect: false,
        schema_version: 1
    }' >"$NEW_ROOT/expose-noncredit-image.json"
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    # @ref LLP 0157#v30-a0-plus46000-accepted-second-same-owner-ims-wds-start-discriminator
    # — derive embedded typed metadata from the exact v36 identity contract.
    diagnostic_contract_json="$(
        emit_diagnostic_contract |
            jq -Rn 'reduce inputs as $line ({};
                ($line | capture("^(?<key>[A-Za-z0-9_]+)=(?<value>.*)$")) as $field |
                .[$field.key] = (
                    if ($field.value | test("^(0|[1-9][0-9]*)$"))
                    then ($field.value | tonumber)
                    else $field.value
                    end
                )
            )'
    )"
    jq --argjson diagnostic_contract "$diagnostic_contract_json" \
        '. + $diagnostic_contract' \
        "$NEW_ROOT/expose-noncredit-image.json" \
        >"$NEW_ROOT/expose-noncredit-image.json.new"
    mv "$NEW_ROOT/expose-noncredit-image.json.new" \
        "$NEW_ROOT/expose-noncredit-image.json"
fi
chmod 0644 "$NEW_ROOT/expose-noncredit-image.json"

if [ "$RUNG17B_STAGE2_CALL_AUDIO" = "1" ]; then
    # This first hardware-integration generation is intentionally diagnostic:
    # derive its larger archive counts after the final staged path exists, and
    # let the shared kernel builder record the closed topology digest in its
    # own reproducibility manifest. Stage-1's pinned archive contract remains
    # unchanged when this explicit arm is absent.
    INITRAMFS_ENTRY_COUNT="$(find "$NEW_ROOT" -printf x | wc -c | tr -d '[:space:]')"
    INITRAMFS_REGULAR_FILE_COUNT="$(
        find "$NEW_ROOT" -type f -printf x | wc -c | tr -d '[:space:]'
    )"
    INITRAMFS_TOPOLOGY_SHA256=""
    {
        echo "builtin_initramfs_entry_count=$INITRAMFS_ENTRY_COUNT"
        echo "builtin_initramfs_regular_file_count=$INITRAMFS_REGULAR_FILE_COUNT"
        echo "builtin_initramfs_topology_sha256=recorded-by-kernel-builder"
    } >>"$OUTPUT_DIR/integration-evidence/rung17-build-identity.txt"
fi

# CONFIG_INITRAMFS_PRESERVE_MTIME=y makes filesystem timestamps part of the
# embedded archive. Canonicalize every entry after the final payload mutation
# so independently built experiment arms do not retain wall-clock entropy.
# @ref LLP 0157#17b-phone-call — a causal A/B must differ only in its admitted
# wire intervention and derived labels, including archive metadata.
find "$NEW_ROOT" -depth -print0 |
    while IFS= read -r -d '' initramfs_path; do
        touch -h -d "@$INITRAMFS_MTIME_EPOCH" -- "$initramfs_path"
    done
find "$NEW_ROOT" -print0 |
    while IFS= read -r -d '' initramfs_path; do
        [ "$(stat -c '%Y' -- "$initramfs_path")" = \
            "$INITRAMFS_MTIME_EPOCH" ] ||
            die "failed to canonicalize initramfs mtime: $initramfs_path"
    done
initramfs_entry_count="$(find "$NEW_ROOT" -printf x | wc -c | tr -d '[:space:]')"
initramfs_regular_file_count="$(
    find "$NEW_ROOT" -type f -printf x | wc -c | tr -d '[:space:]'
)"
[ "$initramfs_entry_count" = "$INITRAMFS_ENTRY_COUNT" ] ||
    die "built-in initramfs entry count changed: $initramfs_entry_count"
[ "$initramfs_regular_file_count" = "$INITRAMFS_REGULAR_FILE_COUNT" ] ||
    die "built-in initramfs regular-file count changed: $initramfs_regular_file_count"

cp "$0" "$OUTPUT_DIR/integration-evidence/"
cp "$BASE_ARTIFACT/boot.img.sha256" \
    "$OUTPUT_DIR/integration-evidence/known-good-boot.img.sha256"

PATH="$BUILD_ROOT/tools/bin:$PATH" \
KERNEL_BASE_DIR="$KERNEL_BASE" \
KERNEL_COMMIT="$BASE_KERNEL_COMMIT" \
KERNEL_CONFIG="$BASE_KERNEL_OUT/.config" \
ABI_SYMLIST="$BASE_KERNEL_OUT/abi_symbollist.raw" \
KERNEL_PATCH_FILE="$SSR_BRIDGE_PATCH" \
KERNEL_PATCH_FILE_2="$QMI_TRACE_PATCH" \
CLANG_DIR="$CLANG_DIR" \
SYSTEM_TRUSTED_KEYS="$TRUSTED_KEY" \
MODULE_SIGNING_CERTS_STATE_DIR="$MODULE_SIGNING_CERTS_STATE_DIR" \
BUILTIN_INITRAMFS_DIR="$NEW_ROOT" \
BUILTIN_INITRAMFS_MTIME_EPOCH="$INITRAMFS_MTIME_EPOCH" \
BUILTIN_INITRAMFS_EXPECTED_TOPOLOGY_SHA256="$INITRAMFS_TOPOLOGY_SHA256" \
BOOT_CMDLINE_APPEND="rdinit=/expose-init init=/expose-init expose.probe=$OUTPUT_LABEL panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2" \
DISABLE_MODULE_SIG_PROTECT=1 \
KBUILD_BUILD_USER=kleaf \
KBUILD_BUILD_HOST=expose-rung17-builder1000 \
KBUILD_BUILD_TIMESTAMP='Sat Aug 16 00:04:49 UTC 2025' \
MAKE_JOBS="${MAKE_JOBS:-80}" \
LABEL="$OUTPUT_LABEL" \
"$KERNEL_BUILD_SCRIPT" \
    "$STOCK_BOOT" "$OUTPUT_DIR"

if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    module_signing_state_after="$(
        sha256sum "${module_signing_cert_files[@]}"
    )"
    [ "$module_signing_state_after" = "$module_signing_state_before" ] ||
        die "the pinned module-signing state changed during the build"
fi

sha256sum "$OUTPUT_DIR/boot.img" >"$OUTPUT_DIR/boot.img.sha256"
echo "Built N-CLEAR rung 17 native QRTR inventory image:"
echo "  $OUTPUT_DIR/boot.img"
cat "$OUTPUT_DIR/boot.img.sha256"
