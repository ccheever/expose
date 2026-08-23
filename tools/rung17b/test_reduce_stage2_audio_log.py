#!/usr/bin/env python3
"""Tests for the closed Stage-2 fragmented audio-log reducer."""

from __future__ import annotations

from io import BytesIO
import unittest

from tools.rung17b.reduce_stage2_audio_log import AudioLogError, reduce_audio_log


STREAM = (
    b"agm_call_audio_protection direction=rx-pre status=absent "
    b"agm_call_audio_protection direction=rx-prepared status=absent "
    b"agm_call_audio_protection direction=rx-primed status=absent "
    b"agm_call_audio_protection direction=tx-prepared status=absent "
    b"agm_call_audio_route control=aw_dev_0_prof result=verified "
    b"agm_call_audio_protection direction=rx-post status=absent "
    b"agm_call_audio_protection direction=tx-post status=absent "
    b"agm_call_audio_direction direction=rx route=receiver-earpiece aif=x "
    b"physical_controls=3 physical_route=1 started=1 ready=1 "
    b"agm_call_audio_direction direction=tx route=handset-mic aif=y "
    b"physical_controls=17 physical_route=1 started=1 ready=1 "
    b"agm_call_audio_ready route=handset-two-way rx_ready=1 tx_ready=1 "
    b"two_way_ready=1 "
    b"agm_call_audio_result setup=verified route=handset-two-way "
    b"rx_ready=1 tx_ready=1 two_way_ready=1 cleanup_failures=0 "
)


def log_for(stream: bytes) -> bytes:
    split = (73, 149, 257, 401)
    chunks: list[bytes] = []
    start = 0
    for end in split + (len(stream),):
        chunks.append(stream[start:end])
        start = end
    return b"noise\n" + b"".join(
        b"EXPOSE payload event=payload_tool_output label=rung17b_audio idx="
        + str(index).encode() + b" data=" + chunk + b"\n"
        for index, chunk in enumerate(chunks)
    )


class ReduceStage2AudioLogTests(unittest.TestCase):
    def test_reconstructs_clean_two_way_result(self) -> None:
        result = reduce_audio_log(BytesIO(log_for(STREAM)))
        self.assertTrue(result.rx_ready)
        self.assertTrue(result.tx_ready)
        self.assertTrue(result.two_way_ready)
        self.assertTrue(result.receiver_profile_verified)
        self.assertEqual(result.receiver_controls, 3)
        self.assertEqual(result.handset_mic_controls, 17)
        self.assertEqual(result.protection_absent_checks, 6)
        self.assertEqual(result.forbidden_markers, 0)
        self.assertTrue(result.setup_verified)
        self.assertEqual(result.cleanup_failures, 0)

    def test_forbidden_tag_is_counted(self) -> None:
        result = reduce_audio_log(BytesIO(log_for(STREAM + b"0xc0000029 ")))
        self.assertEqual(result.forbidden_markers, 1)

    def test_missing_chunk_fails_closed(self) -> None:
        damaged = log_for(STREAM).replace(b"idx=1 ", b"idx=2 ", 1)
        with self.assertRaisesRegex(AudioLogError, "missing"):
            reduce_audio_log(BytesIO(damaged))

    def test_missing_terminal_fails_closed(self) -> None:
        with self.assertRaisesRegex(AudioLogError, "terminal"):
            reduce_audio_log(BytesIO(log_for(STREAM.split(
                b"agm_call_audio_result", 1
            )[0])))


if __name__ == "__main__":
    unittest.main()
