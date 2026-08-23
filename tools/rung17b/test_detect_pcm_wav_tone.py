#!/usr/bin/env python3
"""Tests for the privacy-safe rung-17b Hann-window tone detector."""

from __future__ import annotations

from io import BytesIO
import math
import struct
import unittest

from tools.rung17b.detect_pcm_wav_tone import ToneConfig, detect_tone
from tools.rung17b.reduce_pcm_wav_metrics import WavError


def wav_tone(*, frequency: int, tone_start_ms: int, tone_end_ms: int,
             duration_ms: int = 2500, sample_rate: int = 16000,
             channels: int = 1, amplitude: int = 16000,
             invert_second_channel: bool = False) -> bytes:
    samples: list[int] = []
    for frame in range(duration_ms * sample_rate // 1000):
        time_ms = frame * 1000 / sample_rate
        sample = 0
        if tone_start_ms <= time_ms < tone_end_ms:
            sample = round(amplitude * math.sin(2.0 * math.pi * frequency * frame / sample_rate))
        samples.append(sample)
        if channels == 2:
            samples.append(-sample if invert_second_channel else sample)
    pcm = b"".join(struct.pack("<h", sample) for sample in samples)
    block_align = channels * 2
    return (
        b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVE"
        b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, sample_rate,
                                sample_rate * block_align, block_align, 16)
        + b"data" + struct.pack("<I", len(pcm)) + pcm
    )


class DetectPcmWavToneTests(unittest.TestCase):
    def test_detects_one_second_1khz_interval(self) -> None:
        result = detect_tone(BytesIO(wav_tone(
            frequency=1000, tone_start_ms=500, tone_end_ms=1500,
        )))
        self.assertTrue(result.detected)
        self.assertGreaterEqual(result.longest_run_ms, 900)
        self.assertLessEqual(-6300, result.peak_dbfs_milli)
        self.assertGreaterEqual(-5900, result.peak_dbfs_milli)
        self.assertGreaterEqual(result.first_center_ms, 450)
        self.assertLessEqual(result.last_center_ms, 1550)

    def test_rejects_wrong_frequency(self) -> None:
        result = detect_tone(BytesIO(wav_tone(
            frequency=700, tone_start_ms=500, tone_end_ms=1800,
        )))
        self.assertFalse(result.detected)
        self.assertEqual(result.above_threshold_windows, 0)

    def test_checks_channels_independently(self) -> None:
        result = detect_tone(BytesIO(wav_tone(
            frequency=1000, tone_start_ms=500, tone_end_ms=1500,
            channels=2, invert_second_channel=True,
        )))
        self.assertTrue(result.detected)
        self.assertIn(result.peak_channel, (0, 1))

    def test_interval_can_isolate_a_direction_window(self) -> None:
        result = detect_tone(
            BytesIO(wav_tone(
                frequency=1000, tone_start_ms=500, tone_end_ms=1500,
            )),
            ToneConfig(start_ms=1700, end_ms=2400),
        )
        self.assertFalse(result.detected)

    def test_invalid_interval_fails_closed(self) -> None:
        with self.assertRaisesRegex(WavError, "outside"):
            detect_tone(
                BytesIO(wav_tone(
                    frequency=1000, tone_start_ms=500, tone_end_ms=1500,
                )),
                ToneConfig(start_ms=0, end_ms=9999),
            )

    def test_output_does_not_contain_samples(self) -> None:
        source = wav_tone(
            frequency=1000, tone_start_ms=500, tone_end_ms=1500,
            amplitude=12345,
        )
        result = detect_tone(BytesIO(source))
        encoded = result.encode(ToneConfig())
        tone_pcm_offset = 44 + 500 * 16000 // 1000 * 2
        self.assertNotIn(source[tone_pcm_offset:tone_pcm_offset + 16], encoded)
        self.assertNotIn(b"12345", encoded)


if __name__ == "__main__":
    unittest.main()
