#!/usr/bin/env python3
"""Reduce one bounded PCM WAV stream to privacy-safe acoustic metrics."""

from __future__ import annotations

import math
import struct
import sys
from dataclasses import dataclass
from typing import BinaryIO


MAX_WAV_BYTES = 32 * 1024 * 1024


class WavError(Exception):
    """The volatile recorder output is not the admitted PCM WAV shape."""


@dataclass(frozen=True)
class Pcm16Wav:
    channels: int
    sample_rate: int
    frames: int
    pcm: bytes
    envelope_bytes: int


def parse_pcm16_wav(source: BinaryIO) -> Pcm16Wav:
    """Read and validate the one admitted canonical PCM16 WAV shape."""
    data = source.read(MAX_WAV_BYTES + 1)
    if len(data) > MAX_WAV_BYTES:
        raise WavError("WAV exceeds the bounded input limit")
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise WavError("invalid WAV envelope")
    if struct.unpack_from("<I", data, 4)[0] + 8 != len(data):
        raise WavError("WAV length is not canonical")

    offset = 12
    format_fields: tuple[int, int, int, int, int, int] | None = None
    pcm: bytes | None = None
    while offset < len(data):
        if offset + 8 > len(data):
            raise WavError("truncated WAV chunk")
        chunk_id = data[offset:offset + 4]
        chunk_size = struct.unpack_from("<I", data, offset + 4)[0]
        value_start = offset + 8
        value_end = value_start + chunk_size
        padded_end = value_end + (chunk_size & 1)
        if value_end > len(data) or padded_end > len(data):
            raise WavError("WAV chunk exceeds the envelope")
        if chunk_id == b"fmt ":
            if format_fields is not None or chunk_size != 16:
                raise WavError("WAV format chunk is not unique PCM16")
            format_fields = struct.unpack_from("<HHIIHH", data, value_start)
        elif chunk_id == b"data":
            if pcm is not None:
                raise WavError("WAV data chunk is not unique")
            pcm = data[value_start:value_end]
        offset = padded_end
    if offset != len(data) or format_fields is None or pcm is None:
        raise WavError("WAV is incomplete")

    audio_format, channels, sample_rate, byte_rate, block_align, bits = format_fields
    if (audio_format != 1 or channels not in (1, 2) or
            not 8000 <= sample_rate <= 192000 or bits != 16 or
            block_align != channels * 2 or
            byte_rate != sample_rate * block_align or
            len(pcm) == 0 or len(pcm) % block_align != 0):
        raise WavError("WAV PCM format is not admitted")

    return Pcm16Wav(
        channels=channels,
        sample_rate=sample_rate,
        frames=len(pcm) // block_align,
        pcm=pcm,
        envelope_bytes=len(data),
    )


def reduce_wav(source: BinaryIO) -> bytes:
    # @ref LLP 0157#17b-phone-call — acoustic discovery may retain aggregate
    # energy only; spoken audio payload never enters host evidence.
    wav = parse_pcm16_wav(source)
    sample_count = len(wav.pcm) // 2
    nonzero = 0
    peak = 0
    square_sum = 0
    for (sample,) in struct.iter_unpack("<h", wav.pcm):
        absolute = abs(sample)
        if absolute:
            nonzero += 1
        if absolute > peak:
            peak = absolute
        square_sum += sample * sample
    rms_milli = math.isqrt((square_sum * 1_000_000) // sample_count)
    return (
        f"audio_bytes={wav.envelope_bytes}\n"
        f"audio_channels={wav.channels}\n"
        f"audio_sample_rate={wav.sample_rate}\n"
        f"audio_frames={wav.frames}\n"
        f"audio_nonzero_samples={nonzero}\n"
        f"audio_peak_abs={peak}\n"
        f"audio_rms_abs_milli={rms_milli}\n"
    ).encode("ascii")


def main() -> int:
    try:
        sys.stdout.buffer.write(reduce_wav(sys.stdin.buffer))
        sys.stdout.buffer.flush()
        return 0
    except (OSError, WavError):
        print("PCM WAV reduction failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
