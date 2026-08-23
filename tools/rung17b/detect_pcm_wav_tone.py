#!/usr/bin/env python3
"""Reduce a volatile PCM16 WAV to privacy-safe Hann-window tone evidence."""

from __future__ import annotations

import argparse
import math
import struct
import sys
from dataclasses import dataclass
from typing import BinaryIO

try:
    from tools.rung17b.reduce_pcm_wav_metrics import WavError, parse_pcm16_wav
except ModuleNotFoundError:  # Direct execution from tools/rung17b.
    from reduce_pcm_wav_metrics import WavError, parse_pcm16_wav  # type: ignore[no-redef]


@dataclass(frozen=True)
class ToneConfig:
    target_hz: int = 1000
    window_ms: int = 100
    hop_ms: int = 20
    threshold_dbfs_milli: int = -30000
    minimum_duration_ms: int = 500
    start_ms: int = 0
    end_ms: int | None = None


@dataclass(frozen=True)
class ToneResult:
    sample_rate: int
    channels: int
    analyzed_start_ms: int
    analyzed_end_ms: int
    windows: int
    peak_dbfs_milli: int
    peak_channel: int
    above_threshold_windows: int
    longest_run_windows: int
    longest_run_ms: int
    first_center_ms: int
    last_center_ms: int
    detected: bool

    def encode(self, config: ToneConfig) -> bytes:
        return (
            "tone_detector_schema=rung17b-hann-tone-v1\n"
            f"tone_target_hz={config.target_hz}\n"
            f"tone_window_ms={config.window_ms}\n"
            f"tone_hop_ms={config.hop_ms}\n"
            f"tone_threshold_dbfs_milli={config.threshold_dbfs_milli}\n"
            f"tone_minimum_duration_ms={config.minimum_duration_ms}\n"
            f"tone_sample_rate={self.sample_rate}\n"
            f"tone_channels={self.channels}\n"
            f"tone_analyzed_start_ms={self.analyzed_start_ms}\n"
            f"tone_analyzed_end_ms={self.analyzed_end_ms}\n"
            f"tone_windows={self.windows}\n"
            f"tone_peak_dbfs_milli={self.peak_dbfs_milli}\n"
            f"tone_peak_channel={self.peak_channel}\n"
            f"tone_above_threshold_windows={self.above_threshold_windows}\n"
            f"tone_longest_run_windows={self.longest_run_windows}\n"
            f"tone_longest_run_ms={self.longest_run_ms}\n"
            f"tone_first_center_ms={self.first_center_ms}\n"
            f"tone_last_center_ms={self.last_center_ms}\n"
            f"tone_detected={int(self.detected)}\n"
        ).encode("ascii")


def _validate_config(config: ToneConfig, sample_rate: int, total_ms: int) -> None:
    if not 20 <= config.window_ms <= 1000:
        raise WavError("tone window is outside the admitted range")
    if not 1 <= config.hop_ms <= config.window_ms:
        raise WavError("tone hop is outside the admitted range")
    if not 20 <= config.target_hz <= sample_rate // 2 - 20:
        raise WavError("target frequency is outside the admitted range")
    if not -180000 <= config.threshold_dbfs_milli <= 0:
        raise WavError("tone threshold is outside the admitted range")
    if not config.window_ms <= config.minimum_duration_ms <= 30000:
        raise WavError("minimum tone duration is outside the admitted range")
    end_ms = total_ms if config.end_ms is None else config.end_ms
    if config.start_ms < 0 or end_ms <= config.start_ms or end_ms > total_ms:
        raise WavError("analysis interval is outside the WAV")
    if end_ms - config.start_ms < config.window_ms:
        raise WavError("analysis interval is shorter than one window")


def detect_tone(source: BinaryIO, config: ToneConfig = ToneConfig()) -> ToneResult:
    """Return aggregate 1 kHz evidence without retaining PCM in the result."""
    # @ref LLP 0157#17b-phone-call — the independent acoustic oracle retains
    # only bounded spectral aggregates; call audio and spoken payload remain
    # volatile and never enter the evidence directory.
    wav = parse_pcm16_wav(source)
    total_ms = wav.frames * 1000 // wav.sample_rate
    _validate_config(config, wav.sample_rate, total_ms)

    end_ms = total_ms if config.end_ms is None else config.end_ms
    first_frame = config.start_ms * wav.sample_rate // 1000
    end_frame = end_ms * wav.sample_rate // 1000
    window_frames = config.window_ms * wav.sample_rate // 1000
    hop_frames = config.hop_ms * wav.sample_rate // 1000
    if window_frames < 2 or hop_frames < 1:
        raise WavError("sample rate cannot represent the detector windows")

    samples = tuple(value[0] for value in struct.iter_unpack("<h", wav.pcm))
    hann = tuple(
        0.5 - 0.5 * math.cos(2.0 * math.pi * index / (window_frames - 1))
        for index in range(window_frames)
    )
    phase_scale = 2.0 * math.pi * config.target_hz / wav.sample_rate
    cosine = tuple(hann[index] * math.cos(phase_scale * index)
                   for index in range(window_frames))
    sine = tuple(hann[index] * math.sin(phase_scale * index)
                 for index in range(window_frames))
    amplitude_scale = 2.0 / (sum(hann) * 32768.0)

    peak_dbfs_milli = -200000
    peak_channel = 0
    above_threshold_windows = 0
    current_run = 0
    longest_run = 0
    longest_start = -1
    current_start = -1
    windows = 0

    for frame_start in range(first_frame, end_frame - window_frames + 1, hop_frames):
        window_peak = -200000
        window_peak_channel = 0
        for channel in range(wav.channels):
            real = 0.0
            imaginary = 0.0
            sample_index = frame_start * wav.channels + channel
            for offset in range(window_frames):
                value = samples[sample_index + offset * wav.channels]
                real += value * cosine[offset]
                imaginary -= value * sine[offset]
            amplitude = math.hypot(real, imaginary) * amplitude_scale
            dbfs_milli = (
                -200000 if amplitude <= 1e-10
                else max(-200000, min(0, round(20000.0 * math.log10(amplitude))))
            )
            if dbfs_milli > window_peak:
                window_peak = dbfs_milli
                window_peak_channel = channel

        if window_peak > peak_dbfs_milli:
            peak_dbfs_milli = window_peak
            peak_channel = window_peak_channel
        if window_peak >= config.threshold_dbfs_milli:
            above_threshold_windows += 1
            if current_run == 0:
                current_start = windows
            current_run += 1
            if current_run > longest_run:
                longest_run = current_run
                longest_start = current_start
        else:
            current_run = 0
            current_start = -1
        windows += 1

    if windows == 0:
        raise WavError("analysis interval yielded no complete window")

    longest_run_ms = (
        0 if longest_run == 0
        else config.window_ms + (longest_run - 1) * config.hop_ms
    )
    if longest_run == 0:
        first_center_ms = -1
        last_center_ms = -1
    else:
        first_center_ms = (
            config.start_ms + longest_start * config.hop_ms + config.window_ms // 2
        )
        last_center_ms = first_center_ms + (longest_run - 1) * config.hop_ms

    return ToneResult(
        sample_rate=wav.sample_rate,
        channels=wav.channels,
        analyzed_start_ms=config.start_ms,
        analyzed_end_ms=end_ms,
        windows=windows,
        peak_dbfs_milli=peak_dbfs_milli,
        peak_channel=peak_channel,
        above_threshold_windows=above_threshold_windows,
        longest_run_windows=longest_run,
        longest_run_ms=longest_run_ms,
        first_center_ms=first_center_ms,
        last_center_ms=last_center_ms,
        detected=longest_run_ms >= config.minimum_duration_ms,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-hz", type=int, default=1000)
    parser.add_argument("--window-ms", type=int, default=100)
    parser.add_argument("--hop-ms", type=int, default=20)
    parser.add_argument("--threshold-dbfs-milli", type=int, default=-30000)
    parser.add_argument("--minimum-duration-ms", type=int, default=500)
    parser.add_argument("--start-ms", type=int, default=0)
    parser.add_argument("--end-ms", type=int)
    args = parser.parse_args()
    config = ToneConfig(
        target_hz=args.target_hz,
        window_ms=args.window_ms,
        hop_ms=args.hop_ms,
        threshold_dbfs_milli=args.threshold_dbfs_milli,
        minimum_duration_ms=args.minimum_duration_ms,
        start_ms=args.start_ms,
        end_ms=args.end_ms,
    )
    try:
        sys.stdout.buffer.write(detect_tone(sys.stdin.buffer, config).encode(config))
        sys.stdout.buffer.flush()
        return 0
    except (OSError, WavError, ValueError):
        print("PCM WAV tone detection failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
