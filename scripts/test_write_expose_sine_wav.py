#!/usr/bin/env python3
"""Host check of the shipped sine-WAV writer used by the rung-11 image."""

from __future__ import annotations

import os
import sys
import tempfile
import wave

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from write_expose_sine_wav import write_sine_wav  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "sine.wav")
        write_sine_wav(path, rate=48000, channels=2, duration_s=0.5)
        with wave.open(path, "r") as wav:
            if wav.getnchannels() != 2:
                raise SystemExit(f"channels={wav.getnchannels()}")
            if wav.getframerate() != 48000:
                raise SystemExit(f"rate={wav.getframerate()}")
            if wav.getsampwidth() != 2:
                raise SystemExit(f"width={wav.getsampwidth()}")
            expected = 24000
            if wav.getnframes() != expected:
                raise SystemExit(f"frames={wav.getnframes()} expected={expected}")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
