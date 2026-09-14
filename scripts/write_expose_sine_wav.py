#!/usr/bin/env python3
"""Write a bounded PCM sine WAV for the rung-11 audio probe."""

from __future__ import annotations

import argparse
import math
import struct
import wave


def write_sine_wav(
    path: str,
    *,
    rate: int = 48000,
    channels: int = 2,
    duration_s: float = 0.5,
    freq_hz: float = 440.0,
    amplitude: int = 8000,
) -> None:
    if rate <= 0 or channels <= 0 or duration_s <= 0:
        raise ValueError("rate, channels, and duration_s must be positive")
    nframes = int(rate * duration_s)
    with wave.open(path, "w") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        frames = bytearray()
        for i in range(nframes):
            sample = int(amplitude * math.sin(2.0 * math.pi * freq_hz * i / rate))
            packed = struct.pack("<h", sample)
            frames.extend(packed * channels)
        wav.writeframes(bytes(frames))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("--rate", type=int, default=48000)
    parser.add_argument("--channels", type=int, default=2)
    parser.add_argument("--duration", type=float, default=0.5)
    args = parser.parse_args()
    write_sine_wav(
        args.path, rate=args.rate, channels=args.channels, duration_s=args.duration
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
