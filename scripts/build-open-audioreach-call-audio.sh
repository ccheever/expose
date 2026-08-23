#!/usr/bin/env bash
set -euo pipefail

# Build the rung-17b call-audio process as one static aarch64 ELF from a
# coherent, fully open AudioReach source set. No Android/vendor executable or
# shared library is an input. The target's admitted stock-KMI kernel, ADSP
# firmware, and calibration data remain separately accounted Tier-3 inputs.
#
# @ref LLP 0104#required-for-bar-b-real-phone-viability — Bar-B telephony is
# native-only; a vendor-library adapter cannot earn credit.
# @ref LLP 0157#17b-phone-call — this executable owns the live RX/TX voice
# graph and physical microphone/speaker route.

if [[ $# -ne 1 ]]; then
    echo "usage: $0 ABSOLUTE_OUTPUT_DIRECTORY" >&2
    exit 2
fi

OUTPUT_DIR="$1"
case "$OUTPUT_DIR" in
    /*) ;;
    *) echo "output directory must be absolute" >&2; exit 2 ;;
esac

AARCH64_CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
AARCH64_STRIP="${AARCH64_STRIP:-aarch64-linux-gnu-strip}"
AARCH64_READELF="${AARCH64_READELF:-aarch64-linux-gnu-readelf}"
AARCH64_NM="${AARCH64_NM:-aarch64-linux-gnu-nm}"
SOURCE_CACHE="${EXPOSE_OPEN_AUDIO_SOURCE_CACHE:-/tmp/expose-open-audio-source-cache}"
CALL_AUDIO_ROUTE="${RUNG17B_AGM_CALL_AUDIO_ROUTE:-speaker-diagnostic}"
BUILD_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/expose-open-audio.XXXXXX")"
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RUNG17B_TARGET_MANIFEST="${RUNG17B_TARGET_MANIFEST:-}"
TARGET_GENERATOR="$REPO_ROOT/tools/rung17b/generate_target.py"
TARGET_MANIFEST_PATH=""
TARGET_HEADER=""
TARGET_MODE="diagnostic-unbound"

case "$CALL_AUDIO_ROUTE" in
    speaker-diagnostic) CALL_AUDIO_ROUTE_DEFINE=0 ;;
    handset-tx-only) CALL_AUDIO_ROUTE_DEFINE=1 ;;
    handset-two-way) CALL_AUDIO_ROUTE_DEFINE=2 ;;
    *)
        echo "invalid RUNG17B_AGM_CALL_AUDIO_ROUTE: $CALL_AUDIO_ROUTE" >&2
        exit 2
        ;;
esac

GRAPHMGR_URL="https://github.com/AudioReach/audioreach-graphmgr.git"
GRAPHMGR_PIN="a39867a172b29754df9acca038cc28edcbec7a57"
GRAPHSERVICES_URL="https://github.com/AudioReach/audioreach-graphservices.git"
GRAPHSERVICES_PIN="4ce3037f99c4dff402bd9f09f279d82941b3a431"
CONF_URL="https://github.com/AudioReach/audioreach-conf.git"
CONF_PIN="a1ad7d6fcabcba00bd0db3abe435abef36342bee"
KERNEL_HEADERS_URL="https://github.com/AudioReach/audioreach-kernel.git"
KERNEL_HEADERS_PIN="9fd751c962e0a56c35cc765386722226b3cacc36"
TINYALSA_URL="https://github.com/tinyalsa/tinyalsa.git"
TINYALSA_PIN="9fab97ca07184371ecad81154d1dadb09d0fa7cf"
EXPAT_URL="https://github.com/libexpat/libexpat.git"
EXPAT_PIN="f31adfd584b7f6c50bbf4d22eb928538ffc9145a"

mkdir -p "$OUTPUT_DIR" "$SOURCE_CACHE" "$BUILD_ROOT/obj"
if [[ -e "$OUTPUT_DIR/expose-agm-call-audio" ]]; then
    echo "refusing to overwrite $OUTPUT_DIR/expose-agm-call-audio" >&2
    exit 1
fi

if [[ -n "$RUNG17B_TARGET_MANIFEST" ]]; then
    command -v python3 >/dev/null
    [[ -f "$TARGET_GENERATOR" ]] || {
        echo "missing rung-17b target generator: $TARGET_GENERATOR" >&2
        exit 1
    }
    TARGET_MANIFEST_PATH="$(readlink -f "$RUNG17B_TARGET_MANIFEST")"
    case "$TARGET_MANIFEST_PATH" in
        "$REPO_ROOT"/*) ;;
        *)
            echo "rung-17b target manifest must be inside the repository" >&2
            exit 1
            ;;
    esac
    [[ -f "$TARGET_MANIFEST_PATH" ]] || {
        echo "missing rung-17b target manifest: $TARGET_MANIFEST_PATH" >&2
        exit 1
    }
    mkdir -p "$BUILD_ROOT/target"
    TARGET_HEADER="$BUILD_ROOT/target/expose-rung17b-target.generated.h"
    python3 "$TARGET_GENERATOR" \
        --input "$TARGET_MANIFEST_PATH" \
        --repo-root "$REPO_ROOT" \
        --require-call-ready \
        --output-header "$TARGET_HEADER" \
        --output-json "$OUTPUT_DIR/expose-rung17b-target.json" \
        --output-sha256 "$OUTPUT_DIR/expose-rung17b-target.sha256"
    TARGET_MODE="call-ready"
fi

clone_pin() {
    local url="$1"
    local pin="$2"
    local name="$3"
    local destination="$SOURCE_CACHE/${name}-${pin}"
    local origin
    local dirty

    if [[ ! -d "$destination/.git" ]]; then
        git clone --filter=blob:none "$url" "$destination"
        git -C "$destination" checkout --detach "$pin"
    fi
    origin="$(git -C "$destination" config --get remote.origin.url)"
    dirty="$(git -C "$destination" status --porcelain --untracked-files=all)"
    if [[ "$(git -C "$destination" rev-parse HEAD)" != "$pin" ]] ||
            [[ "$origin" != "$url" ]] || [[ -n "$dirty" ]]; then
        echo "source cache is not the exact clean pin: $destination" >&2
        exit 1
    fi
    printf '%s\n' "$destination"
}

GRAPHMGR_ROOT="$(clone_pin "$GRAPHMGR_URL" "$GRAPHMGR_PIN" graphmgr)"
GRAPHSERVICES_ROOT="$(clone_pin "$GRAPHSERVICES_URL" "$GRAPHSERVICES_PIN" graphservices)"
CONF_ROOT="$(clone_pin "$CONF_URL" "$CONF_PIN" conf)"
KERNEL_HEADERS_ROOT="$(clone_pin "$KERNEL_HEADERS_URL" "$KERNEL_HEADERS_PIN" kernel)"
TINYALSA_ROOT="$(clone_pin "$TINYALSA_URL" "$TINYALSA_PIN" tinyalsa)"
EXPAT_ROOT="$(clone_pin "$EXPAT_URL" "$EXPAT_PIN" expat)"

command -v "$AARCH64_CC" >/dev/null
command -v "$AARCH64_STRIP" >/dev/null
command -v "$AARCH64_READELF" >/dev/null
command -v "$AARCH64_NM" >/dev/null
command -v cmake >/dev/null
if [[ "$("$AARCH64_CC" -dumpmachine)" != aarch64-linux-gnu ]]; then
    echo "compiler target must be aarch64-linux-gnu" >&2
    exit 1
fi

resolve_compiler_program() {
    local program="$1"
    local resolved

    resolved="$("$AARCH64_CC" -print-prog-name="$program")"
    if [[ "$resolved" != */* ]]; then
        resolved="$(command -v "$resolved")"
    fi
    resolved="$(readlink -f "$resolved")"
    if [[ ! -f "$resolved" ]]; then
        echo "compiler program is not a regular file: $program -> $resolved" >&2
        exit 1
    fi
    printf '%s\n' "$resolved"
}

AARCH64_AS="$(resolve_compiler_program as)"
AARCH64_LD="$(resolve_compiler_program ld)"
AARCH64_COLLECT2="$(resolve_compiler_program collect2)"

cmake -S "$EXPAT_ROOT/expat" -B "$BUILD_ROOT/expat" \
    -DCMAKE_SYSTEM_NAME=Linux \
    -DCMAKE_C_COMPILER="$AARCH64_CC" \
    -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY \
    -DEXPAT_SHARED_LIBS=OFF \
    -DEXPAT_BUILD_DOCS=OFF \
    -DEXPAT_BUILD_EXAMPLES=OFF \
    -DEXPAT_BUILD_TESTS=OFF \
    -DEXPAT_BUILD_TOOLS=OFF \
    -DCMAKE_BUILD_TYPE=Release
cmake --build "$BUILD_ROOT/expat" --parallel
EXPAT_AR="$(sed -n 's/^CMAKE_AR:FILEPATH=//p' "$BUILD_ROOT/expat/CMakeCache.txt")"
EXPAT_RANLIB="$(sed -n 's/^CMAKE_RANLIB:FILEPATH=//p' "$BUILD_ROOT/expat/CMakeCache.txt")"
for tool_path in "$EXPAT_AR" "$EXPAT_RANLIB"; do
    if [[ ! -f "$tool_path" ]]; then
        echo "CMake archive tool is not a regular file: $tool_path" >&2
        exit 1
    fi
done

COMMON_FLAGS=(
    -std=gnu11 -O2 -g0 -ffunction-sections -fdata-sections
    -Wall -Wextra
    -Wno-address-of-packed-member
    -Wno-missing-field-initializers
    -Wno-pointer-to-int-cast
    -Wno-sign-compare
    -Wno-unused-function
    -Wno-unused-label
    -Wno-unused-parameter
    -Wno-unused-variable
    -Werror=implicit-function-declaration
    -Werror=int-conversion
    -Werror=return-type
    -include limits.h
    -include "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-open-audio-log.h"
    -D_GNU_SOURCE
    '-D__unused=__attribute__((__unused__))'
    -DLINUX_ENABLED
    -DAR_OSAL_USE_SYSLOG
    -DAGM_USE_SYSLOG
    -DAGM_MEMLOG_UNSUPPORTED
    -DCARD_STATE_UNSUPPORTED
    -DGSL_EXT_MEM_CACHE_DISABLE
    -DSESSION_ARRAY_SIZE=200
    -UTINYALSA_USES_PLUGINS
    -DUSE_DEFAULT_ACDB_PATH
    '-DACDB_PATH="/expose-acdbdata/"'
    '-DACDB_DELTA_FILE_PATH=/tmp/expose-acdb-delta'
    '-DCARD_DEF_FILE="/expose-card-defs.xml"'
    '-DCARD_DEF_FILE_NATIVE="/expose-card-defs-native.xml"'
)
COMMON_FLAGS+=( "-DEXPOSE_AGM_CALL_ROUTE=$CALL_AUDIO_ROUTE_DEFINE" )

INCLUDE_FLAGS=(
    -I"$GRAPHMGR_ROOT/service/inc/public"
    -I"$GRAPHMGR_ROOT/service/inc/private"
    -I"$GRAPHMGR_ROOT/snd_parser/inc"
    -I"$GRAPHSERVICES_ROOT/ar_osal/api"
    -I"$GRAPHSERVICES_ROOT/ar_osal/src/linux/qcom"
    -I"$GRAPHSERVICES_ROOT/ar_osal/src/linux/qcom/dyn_pd"
    -I"$GRAPHSERVICES_ROOT/ar_util/api"
    -I"$GRAPHSERVICES_ROOT/ar_util/inc"
    -I"$GRAPHSERVICES_ROOT/acdb/api"
    -I"$GRAPHSERVICES_ROOT/acdb/inc"
    -I"$GRAPHSERVICES_ROOT/acdb/ats/api"
    -I"$GRAPHSERVICES_ROOT/acdb/ats/transports/diag/linux/inc"
    -I"$GRAPHSERVICES_ROOT/gpr/api"
    -I"$GRAPHSERVICES_ROOT/gpr/api/private"
    -I"$GRAPHSERVICES_ROOT/gpr/core/inc"
    -I"$GRAPHSERVICES_ROOT/gpr/core/inc/ar_utils/generic"
    -I"$GRAPHSERVICES_ROOT/gpr/core/src"
    -I"$GRAPHSERVICES_ROOT/gpr/datalinks/gpr_lx/inc"
    -I"$GRAPHSERVICES_ROOT/gpr/ext/dynamic_allocation/inc"
    -I"$GRAPHSERVICES_ROOT/gpr/ext/logging/inc"
    -I"$GRAPHSERVICES_ROOT/gsl/api"
    -I"$GRAPHSERVICES_ROOT/gsl/inc"
    -I"$GRAPHSERVICES_ROOT/gsl/rtc_api"
    -I"$GRAPHSERVICES_ROOT/gsl/hw_rsc_api"
    -I"$GRAPHSERVICES_ROOT/gsl/dls_client_api"
    -I"$GRAPHSERVICES_ROOT/spf/api/apm"
    -I"$GRAPHSERVICES_ROOT/spf/api/ar_utils"
    -I"$GRAPHSERVICES_ROOT/spf/api/modules"
    -I"$CONF_ROOT/qcom"
    -I"$KERNEL_HEADERS_ROOT/include/uapi"
    -I"$TINYALSA_ROOT/include"
    -I"$TINYALSA_ROOT/src"
    -I"$EXPAT_ROOT/expat/lib"
    -I"$BUILD_ROOT/expat/expat"
    -I"$REPO_ROOT/src/phase0/nothing-builtin-init/payload"
)

if [[ "$TARGET_MODE" == call-ready ]]; then
    COMMON_FLAGS+=( -DEXPOSE_RUNG17B_CALL_ENABLED=1 )
    INCLUDE_FLAGS+=( -I"$BUILD_ROOT/target" )
fi

OBJECTS=()
OBJECT_INDEX=0
compile_source() {
    local source="$1"
    local object

    printf -v object '%s/obj/%04d.o' "$BUILD_ROOT" "$OBJECT_INDEX"
    OBJECT_INDEX=$((OBJECT_INDEX + 1))
    "$AARCH64_CC" "${COMMON_FLAGS[@]}" "${INCLUDE_FLAGS[@]}" \
        -c "$source" -o "$object"
    OBJECTS+=("$object")
}

compile_source_strict() {
    local source="$1"
    local object

    printf -v object '%s/obj/%04d.o' "$BUILD_ROOT" "$OBJECT_INDEX"
    OBJECT_INDEX=$((OBJECT_INDEX + 1))
    "$AARCH64_CC" "${COMMON_FLAGS[@]}" "${INCLUDE_FLAGS[@]}" \
        -Werror=incompatible-pointer-types -Werror=discarded-qualifiers \
        -c "$source" -o "$object"
    OBJECTS+=("$object")
}

OSAL_SOURCES=(
    src/linux/ar_osal_file_io.c
    src/linux/ar_osal_heap.c
    src/linux/ar_osal_log.c
    src/linux/ar_osal_mem_op.c
    src/linux/ar_osal_mutex.c
    src/linux/ar_osal_signal.c
    src/linux/ar_osal_sleep.c
    src/linux/ar_osal_string.c
    src/linux/ar_osal_thread.c
    src/linux/ar_osal_timer.c
    src/linux/qcom/ar_osal_servreg.c
    src/linux/qcom/dyn_pd/ar_osal_dyn_pd.c
    src/linux/qcom/ar_osal_shmem_db.c
    src/linux/qcom/ar_osal_shmem.c
    src/linux/qcom/ar_osal_shmem_ap.c
)
AR_UTIL_SOURCES=(
    src/ar_util_data_log.c
    src/ar_util_err_detection.c
    src/ar_util_list.c
)
ACDB_SOURCES=(
    src/acdb.c
    src/acdb_command.c
    src/acdb_context_mgr.c
    src/acdb_delta_file_mgr.c
    src/acdb_delta_parser.c
    src/acdb_file_mgr.c
    src/acdb_init.c
    src/acdb_init_utility.c
    src/acdb_parser.c
    src/acdb_utility.c
    src/acdb_data_proc.c
    src/acdb_heap.c
)
GPR_SOURCES=(
    core/src/gpr_drv.c
    core/src/gpr_list.c
    core/src/gpr_main.c
    core/src/gpr_memq.c
    core/src/gpr_drv_island.c
    core/src/gpr_list_island.c
    core/src/gpr_memq_island.c
    core/src/hash_based/gpr_session.c
    core/src/hash_based/gpr_session_island.c
    ext/dynamic_allocation/src/gpr_dynamic_allocation.c
    ext/logging/stub_src/gpr_log_stub.c
    datalinks/gpr_lx/src/gpr_lx.c
    platform/linux/gpr_init_lx_wrapper.c
)
GSL_SOURCES=(
    src/gsl_graph.c
    src/gsl_main.c
    src/gsl_mdf_utils.c
    src/gsl_spf_timeout.c
    src/gsl_shmem_mgr.c
    src/gsl_subgraph.c
    src/gsl_subgraph_pool.c
    src/gsl_common.c
    src/gsl_datapath.c
    src/gsl_dynamic_module_mgr.c
    src/gsl_spf_ss_state.c
    src/gsl_rtc.c
    src/gsl_rtc_main.c
    src/gsl_hw_rsc_mgr.c
    src/gsl_msg_builder.c
    src/gsl_global_persist_cal.c
    src/gsl_dls_client.c
    src/gsl_cshm_mgr.c
)
TINYALSA_SOURCES=(
    src/mixer.c
    src/pcm.c
    src/pcm_hw.c
    src/mixer_hw.c
)
AGM_SOURCES=(
    service/src/graph.c
    service/src/graph_module.c
    service/src/device.c
    service/src/device_hw_ep.c
    service/src/metadata.c
    service/src/session_obj.c
    service/src/utils.c
    service/src/agm.c
    snd_parser/src/snd-card-parser.c
)

for relative in "${OSAL_SOURCES[@]}"; do
    compile_source "$GRAPHSERVICES_ROOT/ar_osal/$relative"
done
compile_source_strict "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-audioreach-syslog.c"
compile_source_strict "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-ar-log-disabled.c"
for relative in "${AR_UTIL_SOURCES[@]}"; do
    compile_source "$GRAPHSERVICES_ROOT/ar_util/$relative"
done
for relative in "${ACDB_SOURCES[@]}"; do
    compile_source "$GRAPHSERVICES_ROOT/acdb/$relative"
done
for relative in "${GPR_SOURCES[@]}"; do
    compile_source "$GRAPHSERVICES_ROOT/gpr/$relative"
done
for relative in "${GSL_SOURCES[@]}"; do
    compile_source "$GRAPHSERVICES_ROOT/gsl/$relative"
done
for relative in "${TINYALSA_SOURCES[@]}"; do
    compile_source "$TINYALSA_ROOT/$relative"
done
for relative in "${AGM_SOURCES[@]}"; do
    compile_source "$GRAPHMGR_ROOT/$relative"
done
compile_source_strict "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-ats-disabled.c"
compile_source_strict "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-tinyalsa-no-plugins.c"
compile_source_strict "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-agm-call-audio.c"

UNSTRIPPED="$BUILD_ROOT/expose-agm-call-audio.unstripped"
FINAL="$OUTPUT_DIR/expose-agm-call-audio"
"$AARCH64_CC" -static -Wl,--gc-sections -Wl,-z,noexecstack \
    -Wl,-Map,"$OUTPUT_DIR/expose-agm-call-audio.link.map" \
    -o "$UNSTRIPPED" "${OBJECTS[@]}" \
    "$BUILD_ROOT/expat/libexpat.a" -pthread -lrt -lm
cp "$UNSTRIPPED" "$FINAL"
"$AARCH64_STRIP" --strip-unneeded "$FINAL"

if "$AARCH64_READELF" -l "$FINAL" | grep -q 'Requesting program interpreter'; then
    echo "unexpected dynamic interpreter in $FINAL" >&2
    exit 1
fi
if "$AARCH64_READELF" -d "$FINAL" 2>/dev/null | grep -q '(NEEDED)'; then
    echo "unexpected shared-library dependency in $FINAL" >&2
    exit 1
fi
UNDEFINED="$BUILD_ROOT/expose-agm-call-audio.undefined.txt"
"$AARCH64_NM" -u "$UNSTRIPPED" > "$UNDEFINED"
if [[ -s "$UNDEFINED" ]]; then
    echo "unexpected undefined symbol in $UNSTRIPPED" >&2
    cat "$UNDEFINED" >&2
    exit 1
fi
strings "$UNSTRIPPED" > "$BUILD_ROOT/expose-agm-call-audio.strings"
if grep -Fq 'libsndcardparser.so' \
        "$BUILD_ROOT/expose-agm-call-audio.strings"; then
    echo "unexpected tinyalsa vendor plugin-loader target in $UNSTRIPPED" >&2
    exit 1
fi

{
    printf 'artifact_sha256='
    sha256sum "$FINAL" | awk '{print $1}'
    printf 'artifact_bytes=%s\n' "$(stat -c %s "$FINAL")"
    printf 'graphmgr=%s\n' "$GRAPHMGR_PIN"
    printf 'graphmgr_tree=%s\n' "$(git -C "$GRAPHMGR_ROOT" rev-parse HEAD^{tree})"
    printf 'graphservices=%s\n' "$GRAPHSERVICES_PIN"
    printf 'graphservices_tree=%s\n' "$(git -C "$GRAPHSERVICES_ROOT" rev-parse HEAD^{tree})"
    printf 'conf=%s\n' "$CONF_PIN"
    printf 'conf_tree=%s\n' "$(git -C "$CONF_ROOT" rev-parse HEAD^{tree})"
    printf 'kernel_headers=%s\n' "$KERNEL_HEADERS_PIN"
    printf 'kernel_headers_tree=%s\n' "$(git -C "$KERNEL_HEADERS_ROOT" rev-parse HEAD^{tree})"
    printf 'tinyalsa=%s\n' "$TINYALSA_PIN"
    printf 'tinyalsa_tree=%s\n' "$(git -C "$TINYALSA_ROOT" rev-parse HEAD^{tree})"
    printf 'expat=%s\n' "$EXPAT_PIN"
    printf 'expat_tree=%s\n' "$(git -C "$EXPAT_ROOT" rev-parse HEAD^{tree})"
    printf 'cc=%s\n' "$("$AARCH64_CC" --version | sed -n '1p')"
    printf 'cc_dumpfullversion=%s\n' "$("$AARCH64_CC" -dumpfullversion)"
    printf 'cc_dumpmachine=%s\n' "$("$AARCH64_CC" -dumpmachine)"
    printf 'cc_sysroot=%s\n' "$("$AARCH64_CC" -print-sysroot)"
    printf 'rung17b_target_mode=%s\n' "$TARGET_MODE"
    printf 'rung17b_call_audio_route=%s\n' "$CALL_AUDIO_ROUTE"
    if [[ "$TARGET_MODE" == call-ready ]]; then
        printf 'rung17b_target_manifest_sha256=%s\n' \
            "$(sha256sum "$TARGET_MANIFEST_PATH" | awk '{print $1}')"
        printf 'rung17b_target_header_sha256=%s\n' \
            "$(sha256sum "$TARGET_HEADER" | awk '{print $1}')"
        printf 'rung17b_target_generator_sha256=%s\n' \
            "$(sha256sum "$TARGET_GENERATOR" | awk '{print $1}')"
    fi
    for input in \
            "$0" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-agm-call-audio.c" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-agm-metadata-wire.h" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-agm-voice-wire.h" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-rung17b-target-runtime.h" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-open-audio-log.h" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-audioreach-syslog.c" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-ar-log-disabled.c" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-ats-disabled.c" \
            "$REPO_ROOT/src/phase0/nothing-builtin-init/payload/expose-tinyalsa-no-plugins.c"; do
        printf 'input_sha256=%s %s\n' "$(sha256sum "$input" | awk '{print $1}')" "$input"
    done
    if [[ "$TARGET_MODE" == call-ready ]]; then
        for input in "$TARGET_GENERATOR" "$TARGET_MANIFEST_PATH" "$TARGET_HEADER"; do
            printf 'input_sha256=%s %s\n' \
                "$(sha256sum "$input" | awk '{print $1}')" "$input"
        done
    fi
    for relative in "${OSAL_SOURCES[@]}"; do
        printf 'upstream_input_sha256=%s %s\n' \
            "$(sha256sum "$GRAPHSERVICES_ROOT/ar_osal/$relative" | awk '{print $1}')" \
            "graphservices/ar_osal/$relative"
    done
    for relative in "${AR_UTIL_SOURCES[@]}"; do
        printf 'upstream_input_sha256=%s %s\n' \
            "$(sha256sum "$GRAPHSERVICES_ROOT/ar_util/$relative" | awk '{print $1}')" \
            "graphservices/ar_util/$relative"
    done
    for relative in "${ACDB_SOURCES[@]}"; do
        printf 'upstream_input_sha256=%s %s\n' \
            "$(sha256sum "$GRAPHSERVICES_ROOT/acdb/$relative" | awk '{print $1}')" \
            "graphservices/acdb/$relative"
    done
    for relative in "${GPR_SOURCES[@]}"; do
        printf 'upstream_input_sha256=%s %s\n' \
            "$(sha256sum "$GRAPHSERVICES_ROOT/gpr/$relative" | awk '{print $1}')" \
            "graphservices/gpr/$relative"
    done
    for relative in "${GSL_SOURCES[@]}"; do
        printf 'upstream_input_sha256=%s %s\n' \
            "$(sha256sum "$GRAPHSERVICES_ROOT/gsl/$relative" | awk '{print $1}')" \
            "graphservices/gsl/$relative"
    done
    for relative in "${TINYALSA_SOURCES[@]}"; do
        printf 'upstream_input_sha256=%s %s\n' \
            "$(sha256sum "$TINYALSA_ROOT/$relative" | awk '{print $1}')" \
            "tinyalsa/$relative"
    done
    for relative in "${AGM_SOURCES[@]}"; do
        printf 'upstream_input_sha256=%s %s\n' \
            "$(sha256sum "$GRAPHMGR_ROOT/$relative" | awk '{print $1}')" \
            "graphmgr/$relative"
    done
    printf 'expat_archive_sha256=%s\n' \
        "$(sha256sum "$BUILD_ROOT/expat/libexpat.a" | awk '{print $1}')"
    for tool in "$AARCH64_CC" "$AARCH64_STRIP" "$AARCH64_READELF" "$AARCH64_NM"; do
        tool_path="$(readlink -f "$(command -v "$tool")")"
        printf 'tool_sha256=%s %s\n' "$(sha256sum "$tool_path" | awk '{print $1}')" "$tool_path"
    done
    for tool_path in "$AARCH64_AS" "$AARCH64_LD" "$AARCH64_COLLECT2" \
            "$EXPAT_AR" "$EXPAT_RANLIB"; do
        printf 'tool_sha256=%s %s\n' \
            "$(sha256sum "$tool_path" | awk '{print $1}')" \
            "$(readlink -f "$tool_path")"
    done
    for runtime in crt1.o crti.o crtbeginT.o crtend.o crtn.o libc.a \
            libc_nonshared.a libgcc.a libgcc_eh.a libm.a libpthread.a \
            librt.a; do
        runtime_path="$("$AARCH64_CC" -print-file-name="$runtime")"
        if [[ ! -f "$runtime_path" ]]; then
            echo "missing toolchain runtime input: $runtime" >&2
            exit 1
        fi
        printf 'toolchain_input_sha256=%s %s\n' \
            "$(sha256sum "$runtime_path" | awk '{print $1}')" \
            "$(readlink -f "$runtime_path")"
    done
    printf 'static_elf=true\n'
    printf 'ats_diagnostic_transport=disabled_open_stub\n'
    printf 'ar_data_logging=disabled_open_stub\n'
    printf 'gpr_packet_logging=upstream_open_stub\n'
    printf 'tinyalsa_plugins=compile_time_disabled_sources_omitted\n'
    printf 'tinyalsa_plugin_loader_target=absent\n'
    printf 'card_defs=disabled_by_runtime_absence_preflight\n'
    printf 'shmem_driver_abi=audio_dma_system_heap_plus_legacy_msm_audio_ion\n'
    printf 'gsl_ext_mem_cache=android_disable_unmap_zero_ref\n'
    printf 'servreg=pd_notifier_disabled_initial_readiness_only_no_ssr_recovery\n'
    printf 'static_glibc_dlfcn_note=unused_rtld_static_init_surface_present\n'
    printf 'upstream_agm_logging=error_literals_only_format_arguments_not_interpreted\n'
    printf 'upstream_graphservices_logging=captured_stderr_via_open_syslog_shim\n'
    printf 'acdb_path=/expose-acdbdata/\n'
    printf 'acdb_path_selection=fixed_use_default_acdb_path\n'
    printf 'acdb_delta=/tmp/expose-acdb-delta\n'
    printf 'acdb_expected_sha256=22b69cc9d077bbadba84aa26b0d830dc9bceec7efce63dc0665c062acf848b6b\n'
    printf 'qwsp_expected_sha256=151c662e72708c6849e74e526bd915c04fc252d42354affa2fae699b6297516d\n'
    printf 'android_vendor_ap_artifacts=none\n'
    printf 'build_root=%s\n' "$BUILD_ROOT"
} > "$OUTPUT_DIR/expose-agm-call-audio.provenance.txt"

sha256sum "$FINAL" "$OUTPUT_DIR/expose-agm-call-audio.provenance.txt" \
    "$OUTPUT_DIR/expose-agm-call-audio.link.map"
