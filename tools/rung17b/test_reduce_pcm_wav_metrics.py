#!/usr/bin/env python3
"""Tests for privacy-safe volatile WAV metric reduction."""

from __future__ import annotations

from io import BytesIO
import struct
import unittest

from tools.rung17b.reduce_pcm_wav_metrics import WavError, reduce_wav


def wav(samples: tuple[int, ...], channels: int = 1,
        sample_rate: int = 16000) -> bytes:
    pcm = b"".join(struct.pack("<h", sample) for sample in samples)
    block_align = channels * 2
    header = (
        b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVE"
        b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, sample_rate,
                                sample_rate * block_align, block_align, 16)
        + b"data" + struct.pack("<I", len(pcm))
    )
    return header + pcm


class ReducePcmWavMetricsTests(unittest.TestCase):
    def test_exact_aggregate_metrics(self) -> None:
        output = reduce_wav(BytesIO(wav((0, 1000, -2000, 3000))))
        self.assertEqual(
            output,
            b"audio_bytes=52\n"
            b"audio_channels=1\n"
            b"audio_sample_rate=16000\n"
            b"audio_frames=4\n"
            b"audio_nonzero_samples=3\n"
            b"audio_peak_abs=3000\n"
            b"audio_rms_abs_milli=1870828\n",
        )

    def test_payload_is_not_retained(self) -> None:
        payload = (12593, 13621, 12593, 13621)
        output = reduce_wav(BytesIO(wav(payload)))
        payload_bytes = b"".join(struct.pack("<h", sample) for sample in payload)
        self.assertNotIn(payload_bytes, output)
        self.assertNotIn(b"12593,13621,12593,13621", output)

    def test_noncanonical_or_unsupported_wav_fails(self) -> None:
        with self.assertRaises(WavError):
            reduce_wav(BytesIO(b"not a wav"))
        trailing = wav((1, 2)) + b"x"
        with self.assertRaisesRegex(WavError, "length"):
            reduce_wav(BytesIO(trailing))
        stereo_misaligned = wav((1, 2, 3), channels=2)
        with self.assertRaisesRegex(WavError, "format"):
            reduce_wav(BytesIO(stereo_misaligned))


if __name__ == "__main__":
    unittest.main()
