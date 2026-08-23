#!/usr/bin/env python3
"""Reduce fragmented Stage0 AGM output to a closed Stage-2 direction result."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from typing import BinaryIO


CHUNK_RE = re.compile(
    rb"^EXPOSE payload event=payload_tool_output label=rung17b_audio "
    rb"idx=(0|[1-9][0-9]*) data=(.*)\r?\n$"
)
FORBIDDEN = (
    b"protected-speaker",
    b"speaker-diagnostic",
    b"Music",
    b"0xc0000029",
    b"0x10013d01",
    b"0x10013d02",
)


class AudioLogError(Exception):
    """The captured audio stream does not satisfy the closed Step-2 shape."""


@dataclass(frozen=True)
class AudioResult:
    chunks: int
    rx_ready: bool
    tx_ready: bool
    two_way_ready: bool
    receiver_profile_verified: bool
    receiver_controls: int
    handset_mic_controls: int
    protection_absent_checks: int
    forbidden_markers: int
    setup_verified: bool
    cleanup_failures: int

    def encode(self) -> bytes:
        return (
            "stage2_audio_reducer_schema=rung17b-stage2-audio-v1\n"
            f"stage2_audio_chunks={self.chunks}\n"
            f"stage2_rx_ready={int(self.rx_ready)}\n"
            f"stage2_tx_ready={int(self.tx_ready)}\n"
            f"stage2_two_way_ready={int(self.two_way_ready)}\n"
            f"stage2_receiver_profile_verified={int(self.receiver_profile_verified)}\n"
            f"stage2_receiver_controls={self.receiver_controls}\n"
            f"stage2_handset_mic_controls={self.handset_mic_controls}\n"
            f"stage2_protection_absent_checks={self.protection_absent_checks}\n"
            f"stage2_forbidden_markers={self.forbidden_markers}\n"
            f"stage2_setup_verified={int(self.setup_verified)}\n"
            f"stage2_cleanup_failures={self.cleanup_failures}\n"
        ).encode("ascii")


def reduce_audio_log(source: BinaryIO) -> AudioResult:
    chunks: list[bytes] = []
    expected_index = 0
    for line in source:
        match = CHUNK_RE.fullmatch(line)
        if match is None:
            continue
        index = int(match.group(1))
        if index != expected_index:
            raise AudioLogError("audio chunks are missing, duplicated, or reordered")
        chunks.append(match.group(2))
        expected_index += 1
    if not chunks:
        raise AudioLogError("audio chunks are absent")

    stream = b"".join(chunks)
    receiver_profile_verified = (
        b"agm_call_audio_route control=aw_dev_0_prof result=verified" in stream
        and b"route=receiver-earpiece" in stream
    )
    forbidden_markers = sum(stream.count(marker) for marker in FORBIDDEN)
    rx_match = re.search(
        rb"agm_call_audio_direction direction=rx route=receiver-earpiece .*?"
        rb"physical_controls=(0|[1-9][0-9]*) .*?ready=([01])",
        stream,
    )
    tx_match = re.search(
        rb"agm_call_audio_direction direction=tx route=handset-mic .*?"
        rb"physical_controls=(0|[1-9][0-9]*) .*?ready=([01])",
        stream,
    )
    ready_match = re.search(
        rb"agm_call_audio_ready .*?rx_ready=([01]) tx_ready=([01]) "
        rb"two_way_ready=([01])",
        stream,
    )
    result_match = re.search(
        rb"agm_call_audio_result setup=(verified|failed) route=handset-two-way "
        rb"rx_ready=([01]) tx_ready=([01]) two_way_ready=([01]) "
        rb"cleanup_failures=(0|[1-9][0-9]*)",
        stream,
    )
    if rx_match is None or tx_match is None or ready_match is None or result_match is None:
        raise AudioLogError("direction or terminal result is absent")

    rx_ready = rx_match.group(2) == b"1" and ready_match.group(1) == b"1"
    tx_ready = tx_match.group(2) == b"1" and ready_match.group(2) == b"1"
    two_way_ready = ready_match.group(3) == b"1"
    setup_verified = (
        result_match.group(1) == b"verified"
        and result_match.group(2) == b"1"
        and result_match.group(3) == b"1"
        and result_match.group(4) == b"1"
    )
    cleanup_failures = int(result_match.group(5))
    protection_absent_checks = len(re.findall(
        rb"agm_call_audio_protection direction="
        rb"(?:rx-pre|rx-prepared|rx-primed|tx-prepared|rx-post|tx-post) "
        rb"status=absent",
        stream,
    ))
    return AudioResult(
        chunks=len(chunks),
        rx_ready=rx_ready,
        tx_ready=tx_ready,
        two_way_ready=two_way_ready,
        receiver_profile_verified=receiver_profile_verified,
        receiver_controls=int(rx_match.group(1)),
        handset_mic_controls=int(tx_match.group(1)),
        protection_absent_checks=protection_absent_checks,
        forbidden_markers=forbidden_markers,
        setup_verified=setup_verified,
        cleanup_failures=cleanup_failures,
    )


def main() -> int:
    try:
        result = reduce_audio_log(sys.stdin.buffer)
        sys.stdout.buffer.write(result.encode())
        sys.stdout.buffer.flush()
        return 0
    except (AudioLogError, OSError, ValueError):
        print("Stage-2 audio log reduction failed", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
