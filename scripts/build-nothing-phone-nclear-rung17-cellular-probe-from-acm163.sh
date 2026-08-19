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
INITRAMFS_MTIME_EPOCH="1755302689"
INITRAMFS_ENTRY_COUNT="207"
INITRAMFS_REGULAR_FILE_COUNT="197"
INITRAMFS_TOPOLOGY_SHA256="9aa09b3b707e71de8bc997c4a09bbf7b32f8f142c8e8c9f20164b5d9496c6127"

IMAGE_NUMBER="${IMAGE_NUMBER:-011}"
EXPOSE_INIT_TAG="nclear-rung17-cellular-mss-qrtr-probe-from-acm163-${IMAGE_NUMBER}"
OUTPUT_LABEL="${OUTPUT_LABEL:-bootimg-nclear-rung17-cellular-mss-qrtr-probe-from-acm163-${IMAGE_NUMBER}}"
BUILD_ROOT="${EXPOSE_BUILD_ROOT:-/home/ccheever/expose-build}"
AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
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
RUNG17B_DIAGNOSTIC_PRE_STRATEGY="${RUNG17B_DIAGNOSTIC_PRE_STRATEGY:-}"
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
QMI_WDS_WIRE_TEST="$REPO_ROOT/tools/rung17b/test_qmi_wds_wire.c"
FETCH_SOURCE="$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung13-fetch-input.c"
EXACT_MODULE_MANIFEST="$REPO_ROOT/docs/d6-fleet/manifests/20260806-n-silver-2601281407-vendor_dlkm-modules-sha256.txt"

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
command -v "$AARCH64_CC" >/dev/null 2>&1 || die "$AARCH64_CC is required"
command -v "$HOST_CC" >/dev/null 2>&1 || die "$HOST_CC is required"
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
# @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification — the sole v18 arm
# selector controls only the sixty-slot pre-window IMSA registration package.
# Both arms compile the same final quiet WDS-RX window.
case "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" in
    ""|query-imsa-registration-60x1s|quiet-imsa-rx-60x1s) ;;
    *) die "RUNG17B_DIAGNOSTIC_PRE_STRATEGY is invalid" ;;
esac
[ -z "$RUNG17B_DIAGNOSTIC_FINAL_OBSERVATION_STRATEGY" ] ||
    die "the v18 IMS diagnostic rejects the inherited final-observation selector"
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    [ "$RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS" = "1" ] ||
        die "the v18 IMS diagnostic requires the sole post-DFS owner schedule"
    [ -z "$RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS" ] &&
        [ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS" ] &&
        [ -z "$RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED" ] ||
        die "the v18 IMS diagnostic rejects historical schedule selectors"
    [ -n "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" ] ||
        die "the v18 IMS diagnostic requires a pre-window strategy"
    [ -z "$QMI_TRACE_PATCH" ] ||
        die "the v18 IMS diagnostic forbids an unadmitted QMI trace patch"
else
    [ -z "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" ] ||
        die "the pre-window strategy is valid only in IMS diagnostic mode"
fi
diagnostic_experiment="ims-owner-passive-connected-sole-post-dfs-pre-imsa-60x1s-read-only"
diagnostic_pre_registration_requests=0
diagnostic_pre_response_successes=0
diagnostic_pre_registration_present=0
diagnostic_pre_transaction_delta=0
diagnostic_pre_final_transaction=3
diagnostic_pre_registration_observation="not-performed"
case "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" in
    query-imsa-registration-60x1s)
        diagnostic_pre_registration_requests=60
        diagnostic_pre_response_successes=60
        diagnostic_pre_registration_present=60
        diagnostic_pre_transaction_delta=60
        diagnostic_pre_final_transaction=63
        diagnostic_pre_registration_observation="required-zero"
        ;;
    quiet-imsa-rx-60x1s)
        ;;
esac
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
        die "the v18 IMS diagnostic requires a pinned module-signing state"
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
"$HOST_CC" -std=c11 -O2 -Wall -Wextra -Werror \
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

[ ! -e "$NEW_ROOT" ] || die "refusing to reuse integration root: $NEW_ROOT"
[ ! -e "$OUTPUT_DIR" ] || die "refusing to reuse output directory: $OUTPUT_DIR"
mkdir -p "$(dirname "$NEW_ROOT")" "$OUTPUT_DIR/integration-evidence"
cp -a "$BASE_ROOT" "$NEW_ROOT"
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
    -DEXPOSE_MODULE_LOAD_PASSES=2 \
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
    qmi_cellular_cppflags+=(
        '-DEXPOSE_RUNG17B_PUBLIC_TEST_DIAL="DIAGNOSTIC-NO-DIAL"'
        -DEXPOSE_RUNG17B_BOOTSTRAP_DIAGNOSTIC_ONLY=1
        -DEXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW=1
        -DEXPOSE_RUNG17B_DIAGNOSTIC_IMSA_FIXED_WINDOW_QUIET=1
    )
    if [ "$RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS" = "1" ]; then
        qmi_cellular_cppflags+=(
            -DEXPOSE_RUNG17B_DIAGNOSTIC_WDS_POLICY_SETTINGS=1
        )
    fi
    if [ "$RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS" = "1" ]; then
        qmi_cellular_cppflags+=(
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS=1
        )
    fi
    if [ "$RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED" = "1" ]; then
        qmi_cellular_cppflags+=(
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED=1
        )
    fi
    if [ "$RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS" = "1" ]; then
        qmi_cellular_cppflags+=(
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_POST_DFS_SETTINGS=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_PASSIVE_CONNECTED=1
            -DEXPOSE_RUNG17B_DIAGNOSTIC_IMS_OWNER_SOLE_POST_DFS_SETTINGS=1
        )
    fi
    case "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" in
        query-imsa-registration-60x1s)
            qmi_cellular_cppflags+=(
                -DEXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUERY=1
            )
            ;;
        quiet-imsa-rx-60x1s)
            qmi_cellular_cppflags+=(
                -DEXPOSE_RUNG17B_DIAGNOSTIC_IMSA_PRE_WINDOW_QUIET=1
            )
            ;;
    esac
fi
"$AARCH64_CC" -static -Os -s -Wall -Wextra -Werror \
    "${qmi_cellular_cppflags[@]}" \
    -o "$NEW_ROOT/expose-qmi-cellular" "$QMI_CELLULAR_SOURCE"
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

# qcom_q6v5_pas has a device-link supplier on soc:qcom,smp2p-modem. These two
# bytes are identical to N-CLEAR's installed 2601281407 vendor_dlkm manifest,
# even though the recoverable source copies came from the retained archive.
install -m 0644 "$SMP2P_STAGE/smp2p.ko" "$NEW_ROOT/lib/modules/smp2p.ko"
install -m 0644 "$SMP2P_STAGE/smp2p_sleepstate.ko" \
    "$NEW_ROOT/lib/modules/smp2p_sleepstate.ko"
install -m 0644 "$SMP2P_STAGE/qrtr-smd.ko" "$NEW_ROOT/lib/modules/qrtr-smd.ko"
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

file "$NEW_ROOT/expose-init" "$NEW_ROOT/expose-tool" \
    "$NEW_ROOT/expose-qrtr-lookup" "$NEW_ROOT/expose-qmi-cellular" \
    "$NEW_ROOT/expose-rung17-cellular-fetch-input" \
    "$NEW_ROOT/expose-exact-native-host-gate" \
    "$NEW_ROOT/expose-pd-mapper" "$NEW_ROOT/expose-tqftpserv" \
    "$NEW_ROOT/expose-rmtfs" |
    grep -c 'ARM aarch64.*statically linked' | grep -qx '9' ||
    die "one or more stage0 executables are not static aarch64"
[ "$(wc -l <"$NEW_ROOT/expose-modules.load")" -eq 174 ] ||
    die "extended module closure is not exactly 174 rows"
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
        echo "variant=nclear-rung17b-ims-bootstrap-no-dial-diagnostic"
        echo "pre_strategy=$RUNG17B_DIAGNOSTIC_PRE_STRATEGY"
        echo "call_action=compile-time-disabled"
        echo "cellular_ui_publication=disabled-diagnostic"
        echo "dial_literal=invalid-diagnostic-sentinel"
        echo "target=diagnostic-none"
        echo "target_credit=none"
        echo "producer_behavior_delta_from_v17=1"
        echo "qmi_tx_wire_delta_from_v17=0"
        echo "qmi_tx_schedule_delta_from_v17=0"
        echo "imsa_rx_indication_contract=registration-0x0023-service-0x0024-v1"
        echo "imsa_rx_allowlist_delta_from_v17=query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1"
        echo "imsa_rx_payload_retention=none"
        echo "imsa_rx_unknown_invalid=1"
        echo "imsa_rx_entry_failure_projection=closed-class-count-v1"
        echo "imsa_pre_window_strategy=$RUNG17B_DIAGNOSTIC_PRE_STRATEGY"
        echo "imsa_pre_window_causal_target=sixty-empty-imsa-registration-query-package-v1"
        echo "imsa_pre_window_causal_projection=whole-request-response-pump-package-v1"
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
        echo "imsa_pre_window_registration_requests=$diagnostic_pre_registration_requests"
        echo "imsa_pre_window_response_successes=$diagnostic_pre_response_successes"
        echo "imsa_pre_window_registration_present=$diagnostic_pre_registration_present"
        echo "imsa_pre_window_registration_nonzero=0"
        echo "imsa_pre_window_initial_transaction=3"
        echo "imsa_pre_window_transaction_delta=$diagnostic_pre_transaction_delta"
        echo "imsa_pre_window_final_transaction=$diagnostic_pre_final_transaction"
        echo "imsa_pre_window_registration_observation=$diagnostic_pre_registration_observation"
        echo "imsa_pre_reverse_filter_prepare=skipped"
        echo "imsa_pre_reverse_filter_query=skipped"
        echo "imsa_pre_reverse_filter_owner=forbidden"
        echo "post_pre_delay_schedule=absolute-monotonic-v1"
        echo "post_pre_delay_ms=8000"
        echo "post_pre_delay_deadline_offset_ms=68000"
        echo "ims_final_observation_continue_after_ready=1"
        echo "ims_final_observation_expected_imsa_status=4"
        echo "ims_final_observation_expected_status=0"
        echo "ims_final_observation_imsa_registration_request_count=0"
        echo "ims_final_observation_imsa_voice_request_count=0"
        echo "ims_final_observation_ims_wds_request_delta=0"
        echo "ims_final_observation_max_lateness_ms=100"
        echo "ims_final_observation_prerequisite_classifier=first-failing-v1"
        echo "ims_final_observation_readiness=not-observed"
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
        echo "ims_wds_failure_recovery_window_ms=3000"
        echo "ims_wds_disconnect_cause_projection=closed-v2-cm"
        echo "ims_wds_bearer_age_bucket_ms=5000"
        echo "ims_wds_bearer_age_bucket_cap=24plus"
        echo "ims_wds_final_age_bucket_ms=3000"
        echo "ims_wds_final_age_bucket_cap=16plus"
        # @ref LLP 0157#17b-phone-call — the v17 image identity binds the
        # legacy-NAS health/registration split without changing its QMI wire.
        echo "legacy_nas_health_contract=terminal-serving-qmi-success-single-known-state-v1"
        echo "legacy_nas_attempts_output_contract=terminal-attempt-count-1-through-7-v1"
        echo "legacy_nas_registration_role=informational-closed-boolean-v1"
        echo "legacy_nas_terminal_contract=closed-v1"
        echo "legacy_nas_max_attempts=7"
        echo "legacy_nas_interval_ms=8000"
        echo "legacy_nas_aux_queries_per_attempt=3"
        echo "legacy_nas_auto_register_max_requests=1"
        echo "legacy_nas_split_qmi_wire_delta=0"
        echo "pdc_qms_contract=bootstrap-vs-call-admission-v1"
        echo "runner_child_status_contract=closed-reducer-primary-v2"
        echo "builtin_initramfs_mtime_epoch=$INITRAMFS_MTIME_EPOCH"
        echo "builtin_initramfs_entry_count=$INITRAMFS_ENTRY_COUNT"
        echo "builtin_initramfs_regular_file_count=$INITRAMFS_REGULAR_FILE_COUNT"
        echo "builtin_initramfs_topology_sha256=$INITRAMFS_TOPOLOGY_SHA256"
        diagnostic_policy_settings_count=0
        diagnostic_post_dfs_settings_count=1
        diagnostic_status_request_count=0
        diagnostic_connected_indication_count=1
        diagnostic_immediate_settings_transaction=0
        diagnostic_post_dfs_settings_transaction=7
        diagnostic_total_settings_count=1
        diagnostic_link_configuration_phase="post-dfs"
        echo "diagnostic_experiment=$diagnostic_experiment"
        echo "wds_policy_settings_request_count=$diagnostic_policy_settings_count"
        echo "ims_owner_post_dfs_settings_request_count=$diagnostic_post_dfs_settings_count"
        echo "ims_owner_connection_status_request_count=$diagnostic_status_request_count"
        echo "ims_owner_connected_indication_required=$diagnostic_connected_indication_count"
        echo "ims_owner_immediate_settings_transaction=$diagnostic_immediate_settings_transaction"
        echo "ims_owner_post_dfs_settings_transaction=$diagnostic_post_dfs_settings_transaction"
        echo "ims_owner_total_settings_request_count=$diagnostic_total_settings_count"
        echo "ims_owner_link_configuration_phase=$diagnostic_link_configuration_phase"
    else
        echo "variant=nclear-rung17-cellular-visible-data"
    fi
    echo "repo_commit=$(git -C "$REPO_ROOT" rev-parse HEAD)"
    echo "builder_sha256=$(sha256sum "$0" | awk '{ print $1 }')"
    echo "qmi_cellular_source_sha256=$(sha256sum "$QMI_CELLULAR_SOURCE" | awk '{ print $1 }')"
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
        echo "diagnostic_purpose=ims-bootstrap-runtime-mutation-no-dial"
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
    echo "module_delta_from_base=qrtr-smd.ko+smp2p.ko+smp2p_sleepstate.ko"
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
    "$QMI_WDS_WIRE_TEST" \
    "$TOOL_SOURCE" \
    "$SND_SPEAKER_CONTROLS" \
    "$SND_AGMPLAY" \
    "$SND_AGM_DEVNODES" \
    "$FETCH_SOURCE" \
    "$QMI_CELLULAR_SOURCE" \
    "$QMI_PDC_WIRE" \
    "$QMI_VOICE_WIRE" \
    "$QMI_WDS_WIRE" \
    "$RUNG17B_DATA_WIRE" \
    "$RUNG17B_PEER_WIRE" \
    "$RUNG17B_TARGET_RUNTIME" \
    "$RUNG17B_TARGET_GENERATOR" \
    "$PAYLOAD" \
    >"$OUTPUT_DIR/integration-evidence/integration-inputs.sha256"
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
        module_archive_build: "acm-163-base-plus-exact-2601281407-modem-transport",
        module_load_force: false,
        module_load_manifest_sha256: $module_manifest_sha256,
        module_load_ordered_count: 174,
        module_sig_protect: false,
        schema_version: 1
    }' >"$NEW_ROOT/expose-noncredit-image.json"
if [ "$RUNG17B_IMS_DIAGNOSTIC" = "1" ]; then
    diagnostic_policy_settings_count=0
    diagnostic_post_dfs_settings_count=1
    diagnostic_status_request_count=0
    diagnostic_connected_indication_count=1
    diagnostic_immediate_settings_transaction=0
    diagnostic_post_dfs_settings_transaction=7
    diagnostic_total_settings_count=1
    diagnostic_link_configuration_phase="post-dfs"
    # @ref LLP 0157#v18-imsa-message-identity-and-entry-drain-classification —
    # noncredit image metadata repeats the complete v18 causal and safety
    # schedule; it is not a host-only side record.
    jq --arg experiment "$diagnostic_experiment" \
        --arg pre_strategy "$RUNG17B_DIAGNOSTIC_PRE_STRATEGY" \
        --arg registration_observation "$diagnostic_pre_registration_observation" \
        --argjson pre_registration_requests "$diagnostic_pre_registration_requests" \
        --argjson pre_response_successes "$diagnostic_pre_response_successes" \
        --argjson pre_registration_present "$diagnostic_pre_registration_present" \
        --argjson pre_transaction_delta "$diagnostic_pre_transaction_delta" \
        --argjson pre_final_transaction "$diagnostic_pre_final_transaction" \
        --argjson policy_settings_count "$diagnostic_policy_settings_count" \
        --argjson post_dfs_settings_count "$diagnostic_post_dfs_settings_count" \
        --argjson status_request_count "$diagnostic_status_request_count" \
        --argjson connected_indication_count "$diagnostic_connected_indication_count" \
        --argjson immediate_settings_transaction "$diagnostic_immediate_settings_transaction" \
        --arg link_configuration_phase "$diagnostic_link_configuration_phase" \
        --argjson post_dfs_settings_transaction "$diagnostic_post_dfs_settings_transaction" \
        --argjson total_settings_count "$diagnostic_total_settings_count" '. + {
        call_action: "compile-time-disabled",
        cellular_ui_publication: "disabled-diagnostic",
        diagnostic_experiment: $experiment,
        diagnostic_purpose: "ims-bootstrap-runtime-mutation-no-dial",
        dial_literal: "invalid-diagnostic-sentinel",
        target: "diagnostic-none",
        producer_behavior_delta_from_v17: 1,
        qmi_tx_wire_delta_from_v17: 0,
        qmi_tx_schedule_delta_from_v17: 0,
        imsa_rx_indication_contract: "registration-0x0023-service-0x0024-v1",
        imsa_rx_allowlist_delta_from_v17: "query-ids-0x0020-0x0021-to-indication-ids-0x0023-0x0024-v1",
        imsa_rx_payload_retention: "none",
        imsa_rx_unknown_invalid: 1,
        imsa_rx_entry_failure_projection: "closed-class-count-v1",
        pre_strategy: $pre_strategy,
        imsa_pre_window_strategy: $pre_strategy,
        imsa_pre_window_causal_target: "sixty-empty-imsa-registration-query-package-v1",
        imsa_pre_window_causal_projection: "whole-request-response-pump-package-v1",
        imsa_pre_window_schedule: "absolute-monotonic-v1",
        imsa_pre_window_slots: 60,
        imsa_pre_window_slot_ms: 1000,
        imsa_pre_window_window_ms: 60000,
        imsa_pre_window_request_deadline_ms: 900,
        imsa_pre_window_max_lateness_ms: 100,
        imsa_pre_window_imsa_entry_drain_count: 1,
        imsa_pre_window_imsa_cutoff_drain_count: 60,
        imsa_pre_window_imsa_drain_checkpoints: 61,
        imsa_pre_window_imsa_indication_message_type: 4,
        imsa_pre_window_imsa_entry_drain_indication_cap: 64,
        imsa_pre_window_imsa_indication_cap_per_slot: 64,
        imsa_pre_window_imsa_type4_cap_exhaustion: "invalid",
        ims_wds_pre_window_entry_drain_count: 1,
        ims_wds_pre_window_entry_required_clean: 1,
        ims_wds_pre_window_cutoff_drain_count: 1,
        ims_wds_pre_window_drain_count: 2,
        ims_wds_pre_window_drain_iteration_cap: 64,
        ims_wds_pre_window_drain_cap_exhaustion: "invalid",
        ims_wds_pre_window_request_delta: 0,
        ims_wds_pre_window_transaction_delta: 0,
        ims_wds_pre_window_cutoff_offset_ms: 60000,
        ims_wds_pre_window_max_lateness_ms: 100,
        ims_wds_pre_window_event_time: "host-boundary-only",
        ims_wds_pre_window_observation: "clean-entry-and-cutoff-rx-only-v1",
        imsa_pre_window_endpoint_pump: "continues-after-response-v1",
        imsa_pre_window_status_contract: "complete0-infrastructure-invalid1-semantic-continuity-invalid2-not-attempted3-v1",
        imsa_pre_window_failure_reachability: "upstream-no-pre-status3-attempted-invalid-terminal-v1",
        imsa_pre_window_registration_requests: $pre_registration_requests,
        imsa_pre_window_response_successes: $pre_response_successes,
        imsa_pre_window_registration_present: $pre_registration_present,
        imsa_pre_window_registration_nonzero: 0,
        imsa_pre_window_initial_transaction: 3,
        imsa_pre_window_transaction_delta: $pre_transaction_delta,
        imsa_pre_window_final_transaction: $pre_final_transaction,
        imsa_pre_window_registration_observation: $registration_observation,
        imsa_pre_reverse_filter_prepare: "skipped",
        imsa_pre_reverse_filter_query: "skipped",
        imsa_pre_reverse_filter_owner: "forbidden",
        post_pre_delay_schedule: "absolute-monotonic-v1",
        post_pre_delay_ms: 8000,
        post_pre_delay_deadline_offset_ms: 68000,
        ims_final_observation_continue_after_ready: 1,
        ims_final_observation_expected_imsa_status: 4,
        ims_final_observation_expected_status: 0,
        ims_final_observation_imsa_registration_request_count: 0,
        ims_final_observation_imsa_voice_request_count: 0,
        ims_final_observation_ims_wds_request_delta: 0,
        ims_final_observation_max_lateness_ms: 100,
        ims_final_observation_prerequisite_classifier: "first-failing-v1",
        ims_final_observation_readiness: "not-observed",
        ims_final_observation_registration_deadline_offset_ms: 1000,
        ims_final_observation_request_timeout_ms: 900,
        ims_final_observation_schedule: "absolute-monotonic-v1",
        ims_final_observation_slot_ms: 3000,
        ims_final_observation_slots: 16,
        ims_final_observation_strategy: "quiet-wds-rx-16x3s",
        ims_final_observation_subslot_ms: 1000,
        ims_final_observation_voice_deadline_offset_ms: 2000,
        ims_final_observation_wds_cutoff_offset_ms: 48000,
        ims_final_observation_wds_drain_count: 33,
        ims_final_observation_wds_post_subslots_offset_ms: 2000,
        ims_final_observation_wds_slot_start_offset_ms: 0,
        ims_final_observation_window_ms: 48000,
        ims_owner_connected_indication_required: $connected_indication_count,
        ims_owner_connection_status_request_count: $status_request_count,
        ims_owner_immediate_settings_transaction: $immediate_settings_transaction,
        ims_owner_link_configuration_phase: $link_configuration_phase,
        ims_owner_post_dfs_settings_request_count: $post_dfs_settings_count,
        ims_owner_post_dfs_settings_transaction: $post_dfs_settings_transaction,
        ims_owner_total_settings_request_count: $total_settings_count,
        ims_wds_bearer_age_bucket_cap: "24plus",
        ims_wds_bearer_age_bucket_ms: 5000,
        ims_wds_disconnect_cause_projection: "closed-v2-cm",
        ims_wds_failure_recovery_window_ms: 3000,
        ims_wds_final_age_bucket_cap: "16plus",
        ims_wds_final_age_bucket_ms: 3000,
        legacy_nas_auto_register_max_requests: 1,
        legacy_nas_aux_queries_per_attempt: 3,
        legacy_nas_health_contract: "terminal-serving-qmi-success-single-known-state-v1",
        legacy_nas_attempts_output_contract: "terminal-attempt-count-1-through-7-v1",
        legacy_nas_interval_ms: 8000,
        legacy_nas_max_attempts: 7,
        legacy_nas_registration_role: "informational-closed-boolean-v1",
        legacy_nas_split_qmi_wire_delta: 0,
        legacy_nas_terminal_contract: "closed-v1",
        pdc_qms_contract: "bootstrap-vs-call-admission-v1",
        runner_child_status_contract: "closed-reducer-primary-v2",
        target_credit: "none",
        wds_policy_settings_request_count: $policy_settings_count
    }' "$NEW_ROOT/expose-noncredit-image.json" \
        >"$NEW_ROOT/expose-noncredit-image.json.new"
    mv "$NEW_ROOT/expose-noncredit-image.json.new" \
        "$NEW_ROOT/expose-noncredit-image.json"
fi
chmod 0644 "$NEW_ROOT/expose-noncredit-image.json"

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
