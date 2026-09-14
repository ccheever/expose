#!/usr/bin/env bash
set -euo pipefail

usage() {
    printf '%s\n' \
        'Usage: prepare-n-silver-maple-playback-root.sh ROOT_DIR MAPLE_WAV CONVERTER_SOURCE TIMEOUT_PATCHER' \
        '' \
        'Derive a full-song N-SILVER playback initramfs from the exact codex287 root.' \
        'The source WAV must be the pinned 48 kHz stereo S16 Maple Leaf Rag recording.'
}

if [ "$#" -ne 4 ]; then
    usage >&2
    exit 1
fi

ROOT_DIR="$1"
MAPLE_WAV="$2"
CONVERTER_SOURCE="$3"
TIMEOUT_PATCHER="$4"
EXPECTED_TOOL_SHA256="fe8283f9404a5293544d5f06becda7cf1a83c5036c6801381c4db2a6fa923ab5"
EXPECTED_PATCHED_TOOL_SHA256="259d174b8ed8f1788fac7143d44dc2932a78ac4d6bbd1cd04811ae119eb1e309"
EXPECTED_RC_SHA256="71a8f6bf500b402d4f7759abef7e8212a9c9ff332ac29894886a8c61f5c53300"
EXPECTED_ATTENDED_WAV_SHA256="e62f99f00ccb0a2097060d84d922400cfedfb731b9520cb23ae8dbcd9f61dd52"
EXPECTED_MAPLE_SHA256="5ba8667d9ed1738ca6b7b13f999b7eda474da5ee644b7c8072327b3ddcbc0e83"
PREPARE_LINE="optional:run-tinyplay aplay_st_d0 /expose-sine-stereo.wav 0 0 /tmp/expose-control/tinyplay-st-d0.txt"
ROUTE_LINE="optional:run-agm-acoustic-probe acoustic_direct_pcm /tmp/expose-control/acoustic-direct-pcm.wav direct-card0-device15 /tmp/expose-control/tinycap-direct-pcm.txt /tmp/expose-control/agmplay-direct-pcm.txt"

for command_name in awk chmod cp mktemp mv python3 readelf sha256sum; do
    if ! command -v "$command_name" >/dev/null 2>&1; then
        echo "ERROR: required command is unavailable: $command_name" >&2
        exit 1
    fi
done

CC="${AARCH64_CC:-aarch64-linux-gnu-gcc}"
if ! command -v "$CC" >/dev/null 2>&1; then
    echo "ERROR: AArch64 compiler is unavailable: $CC" >&2
    exit 1
fi

for required_file in \
        "$ROOT_DIR/expose-tool" \
        "$ROOT_DIR/expose-rc" \
        "$ROOT_DIR/expose-sine-attended.wav" \
        "$ROOT_DIR/expose-tinyplay" \
        "$MAPLE_WAV" \
        "$CONVERTER_SOURCE" \
        "$TIMEOUT_PATCHER"; do
    if [ ! -f "$required_file" ]; then
        echo "ERROR: required file is missing: $required_file" >&2
        exit 1
    fi
done

verify_sha256() {
    local expected="$1"
    local path="$2"
    local actual

    actual="$(sha256sum "$path" | awk '{ print $1 }')"
    if [ "$actual" != "$expected" ]; then
        echo "ERROR: unexpected sha256 for $path" >&2
        echo "expected=$expected" >&2
        echo "actual=$actual" >&2
        exit 1
    fi
}

verify_sha256 "$EXPECTED_TOOL_SHA256" "$ROOT_DIR/expose-tool"
verify_sha256 "$EXPECTED_RC_SHA256" "$ROOT_DIR/expose-rc"
verify_sha256 "$EXPECTED_ATTENDED_WAV_SHA256" "$ROOT_DIR/expose-sine-attended.wav"
verify_sha256 "$EXPECTED_MAPLE_SHA256" "$MAPLE_WAV"

ORIGINAL_TINYPLAY_SHA256="$(sha256sum "$ROOT_DIR/expose-tinyplay" | awk '{ print $1 }')"
CONVERTER_BINARY="$(mktemp "${TMPDIR:-/tmp}/expose-maple-s16-to-s32.XXXXXX")"
PATCHED_TOOL_BINARY="$(mktemp "${TMPDIR:-/tmp}/expose-tool-maple.XXXXXX")"
RC_TEMP="$(mktemp "$ROOT_DIR/expose-rc.maple.XXXXXX")"
cleanup() {
    rm -f "$CONVERTER_BINARY" "$PATCHED_TOOL_BINARY" "$RC_TEMP"
}
trap cleanup EXIT

"$CC" -std=c11 -D_FILE_OFFSET_BITS=64 -Os -static -s \
    -Wall -Wextra -Werror "$CONVERTER_SOURCE" -o "$CONVERTER_BINARY"
if readelf -l "$CONVERTER_BINARY" | grep -q 'Requesting program interpreter'; then
    echo "ERROR: converter is dynamically linked" >&2
    exit 1
fi
python3 "$TIMEOUT_PATCHER" "$ROOT_DIR/expose-tool" "$PATCHED_TOOL_BINARY"
verify_sha256 "$EXPECTED_PATCHED_TOOL_SHA256" "$PATCHED_TOOL_BINARY"

# @ref LLP 0157#11-sound — feed all song frames to one bounded physical-sink
# route, rather than treating PCM generation as sound or resetting the sink.
awk -v prepare_line="$PREPARE_LINE" -v route_line="$ROUTE_LINE" '
    BEGIN {
        prepare_matches = 0
        route_matches = 0
    }
    $0 == prepare_line {
        print "optional:run-tinyplay maple_prepare_01 /maple-leaf-rag-live.wav 0 0 /tmp/expose-control/maple-prepare-01.txt"
        prepare_matches++
        next
    }
    $0 == route_line {
        for (chunk = 1; chunk <= 1; chunk++) {
            suffix = sprintf("%02d", chunk)
            if (chunk > 1) {
                print "optional:run-tinyplay maple_prepare_" suffix " /maple-leaf-rag-live.wav 0 0 /tmp/expose-control/maple-prepare-" suffix ".txt"
            }
            print "optional:run-agm-acoustic-probe maple_chunk_" suffix " /tmp/expose-control/maple-capture.wav direct-card0-device15 /tmp/expose-control/maple-tinycap-" suffix ".txt /tmp/expose-control/maple-agmplay-" suffix ".txt"
        }
        print "optional:read-file-chunks-optional maple_state /tmp/expose-maple-frame-offset 128 64 /tmp/expose-control/maple-state-copy.txt"
        route_matches++
        next
    }
    { print }
    END {
        if (prepare_matches != 1 || route_matches != 1) {
            printf("ERROR: expected one prepare line and one route line; found %d and %d\n", prepare_matches, route_matches) > "/dev/stderr"
            exit 1
        }
    }
' "$ROOT_DIR/expose-rc" > "$RC_TEMP"

if [ "$(grep -c '^optional:run-tinyplay maple_prepare_' "$RC_TEMP")" -ne 1 ] ||
        [ "$(grep -c '^optional:run-agm-acoustic-probe maple_chunk_' "$RC_TEMP")" -ne 1 ]; then
    echo "ERROR: derived rc does not contain exactly one prepare/play pair" >&2
    exit 1
fi

chmod --reference="$ROOT_DIR/expose-rc" "$RC_TEMP"
mv "$RC_TEMP" "$ROOT_DIR/expose-rc"
cp "$MAPLE_WAV" "$ROOT_DIR/maple-leaf-rag-live.wav"
chmod 0644 "$ROOT_DIR/maple-leaf-rag-live.wav"
cp "$CONVERTER_BINARY" "$ROOT_DIR/expose-tinyplay"
chmod 0755 "$ROOT_DIR/expose-tinyplay"
cp "$PATCHED_TOOL_BINARY" "$ROOT_DIR/expose-tool"
chmod 0755 "$ROOT_DIR/expose-tool"

CONVERTER_SOURCE_SHA256="$(sha256sum "$CONVERTER_SOURCE" | awk '{ print $1 }')"
CONVERTER_BINARY_SHA256="$(sha256sum "$ROOT_DIR/expose-tinyplay" | awk '{ print $1 }')"
PATCHED_TOOL_SHA256="$(sha256sum "$ROOT_DIR/expose-tool" | awk '{ print $1 }')"
DERIVED_RC_SHA256="$(sha256sum "$ROOT_DIR/expose-rc" | awk '{ print $1 }')"
printf '%s\n' \
    "base_expose_tool_sha256=$EXPECTED_TOOL_SHA256" \
    "base_expose_rc_sha256=$EXPECTED_RC_SHA256" \
    "base_expose_sine_attended_wav_sha256=$EXPECTED_ATTENDED_WAV_SHA256" \
    "base_expose_tinyplay_sha256=$ORIGINAL_TINYPLAY_SHA256" \
    "maple_source_sha256=$EXPECTED_MAPLE_SHA256" \
    "converter_source_sha256=$CONVERTER_SOURCE_SHA256" \
    "converter_binary_sha256=$CONVERTER_BINARY_SHA256" \
    "patched_expose_tool_sha256=$PATCHED_TOOL_SHA256" \
    "derived_expose_rc_sha256=$DERIVED_RC_SHA256" \
    'maple_total_frames=8099492' \
    'maple_chunk_frames=8099492' \
    'maple_chunk_count=1' \
    'maple_output_scale=1/16 (-24.08 dB)' \
    'maple_fade_frames=960' \
    'agmplay_timeout_seconds=190' \
    'maple_output_format=PCM_S32_LE_stereo_48000Hz' \
    > "$ROOT_DIR/expose-maple-provenance.txt"
chmod 0644 "$ROOT_DIR/expose-maple-provenance.txt"

printf 'Prepared N-SILVER Maple playback root: %s\n' "$ROOT_DIR"
sed -n '1,20p' "$ROOT_DIR/expose-maple-provenance.txt"
