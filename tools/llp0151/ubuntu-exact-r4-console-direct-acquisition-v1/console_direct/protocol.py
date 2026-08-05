"""Closed framing and pure one-use channel state machines."""

from __future__ import annotations

from dataclasses import dataclass
import enum
import struct
from typing import Any

from .common import CandidateError, canonical_bytes, parse_canonical, require


FRAME_MAGIC = b"LLP0151R4FRAMEV1"
SOURCE_PAYLOAD_MAGIC = b"LLP0151R4SOURCE1"
RESULT_PAYLOAD_MAGIC = b"LLP0151R4RESULT1"
HEADER_SIZE = 30
MAX_FRAME_BODY = 16 * 1024 * 1024


class Channel(enum.IntEnum):
    SOURCE = 1
    CONTROL = 2
    RESULT = 3


class Kind(enum.IntEnum):
    HELLO = 1
    HELLO_ACCEPTED = 2
    PRESTATE = 3
    PRESTATE_PERSISTED = 4
    OPERATOR_EVENT = 5
    OBSERVATION_AUTHORITY = 6


@dataclass(frozen=True)
class Frame:
    channel: Channel
    kind: Kind
    sequence: int
    body: dict[str, Any]

    def encode(self) -> bytes:
        require(type(self.sequence) is int and 1 <= self.sequence <= 3, "sequence differs")
        body_raw = canonical_bytes(self.body)
        require(0 < len(body_raw) <= MAX_FRAME_BODY, "frame body exceeds bound")
        return (
            FRAME_MAGIC
            + bytes((int(self.channel), int(self.kind)))
            + struct.pack(">IQ", self.sequence, len(body_raw))
            + body_raw
        )


def decode_frame(
    raw: bytes,
    *,
    channel: Channel,
    kind: Kind,
    sequence: int,
    maximum: int = MAX_FRAME_BODY,
) -> Frame:
    require(len(raw) >= HEADER_SIZE, "frame is truncated")
    require(raw[:16] == FRAME_MAGIC, "frame magic differs")
    require(raw[16] == int(channel), "frame channel differs")
    require(raw[17] == int(kind), "frame type differs")
    observed_sequence, length = struct.unpack(">IQ", raw[18:HEADER_SIZE])
    require(observed_sequence == sequence, "frame sequence differs")
    require(0 < length <= maximum, "frame length differs")
    require(len(raw) == HEADER_SIZE + length, "frame trailing or short bytes")
    value = parse_canonical(raw[HEADER_SIZE:], maximum=maximum)
    require(isinstance(value, dict), "frame body is not an object")
    return Frame(channel=channel, kind=kind, sequence=sequence, body=value)


class SourceState(enum.Enum):
    WAIT_HELLO = "WAIT_HELLO"
    WAIT_REMOTE_EOF = "WAIT_REMOTE_EOF"
    SERVE_ACCEPTED = "SERVE_ACCEPTED"
    SERVE_PAYLOAD = "SERVE_PAYLOAD"
    WAIT_LOCAL_EOF = "WAIT_LOCAL_EOF"
    CLOSED = "CLOSED"


class SourceTranscript:
    """Pure model of the one legal source/config channel sequence."""

    def __init__(self) -> None:
        self.state = SourceState.WAIT_HELLO
        self.consumed = False

    def remote_hello(self, raw: bytes) -> dict[str, Any]:
        require(not self.consumed, "source connection already consumed")
        require(self.state is SourceState.WAIT_HELLO, "source hello order differs")
        frame = decode_frame(
            raw,
            channel=Channel.SOURCE,
            kind=Kind.HELLO,
            sequence=1,
            maximum=4096,
        )
        self.consumed = True
        self.state = SourceState.WAIT_REMOTE_EOF
        return frame.body

    def remote_eof(self) -> None:
        require(self.state is SourceState.WAIT_REMOTE_EOF, "source EOF order differs")
        self.state = SourceState.SERVE_ACCEPTED

    def accepted(self) -> None:
        require(self.state is SourceState.SERVE_ACCEPTED, "source ack order differs")
        self.state = SourceState.SERVE_PAYLOAD

    def payload(self, config_raw: bytes, source_raw: bytes) -> bytes:
        require(self.state is SourceState.SERVE_PAYLOAD, "source payload order differs")
        require(config_raw and source_raw, "source payload is empty")
        self.state = SourceState.WAIT_LOCAL_EOF
        return SOURCE_PAYLOAD_MAGIC + config_raw + source_raw

    def local_eof(self) -> None:
        require(self.state is SourceState.WAIT_LOCAL_EOF, "local source EOF order differs")
        self.state = SourceState.CLOSED


class ControlState(enum.Enum):
    WAIT_HELLO = "WAIT_HELLO"
    SEND_HELLO_ACK = "SEND_HELLO_ACK"
    WAIT_PRESTATE = "WAIT_PRESTATE"
    SEND_PRESTATE_ACK = "SEND_PRESTATE_ACK"
    WAIT_OPERATOR_EVENT = "WAIT_OPERATOR_EVENT"
    WAIT_REMOTE_EOF = "WAIT_REMOTE_EOF"
    SEND_AUTHORITY_ACK = "SEND_AUTHORITY_ACK"
    SEND_LOCAL_EOF = "SEND_LOCAL_EOF"
    CLOSED = "CLOSED"


class ControlTranscript:
    """Pure causal model: prompt/event authority cannot precede prestate."""

    def __init__(self) -> None:
        self.state = ControlState.WAIT_HELLO
        self.consumed = False

    def remote_frame(self, raw: bytes) -> dict[str, Any]:
        if self.state is ControlState.WAIT_HELLO:
            frame = decode_frame(
                raw,
                channel=Channel.CONTROL,
                kind=Kind.HELLO,
                sequence=1,
                maximum=4096,
            )
            self.consumed = True
            self.state = ControlState.SEND_HELLO_ACK
            return frame.body
        if self.state is ControlState.WAIT_PRESTATE:
            frame = decode_frame(
                raw,
                channel=Channel.CONTROL,
                kind=Kind.PRESTATE,
                sequence=2,
            )
            require(
                not _contains_future_event(frame.body),
                "PRESTATE contains a future operator event",
            )
            self.state = ControlState.SEND_PRESTATE_ACK
            return frame.body
        if self.state is ControlState.WAIT_OPERATOR_EVENT:
            frame = decode_frame(
                raw,
                channel=Channel.CONTROL,
                kind=Kind.OPERATOR_EVENT,
                sequence=3,
                maximum=16 * 1024,
            )
            require(frame.body.get("semantic_word") == "PROCEED", "operator word differs")
            self.state = ControlState.WAIT_REMOTE_EOF
            return frame.body
        raise CandidateError("control remote-frame order differs")

    def local_frame(self) -> None:
        if self.state is ControlState.SEND_HELLO_ACK:
            self.state = ControlState.WAIT_PRESTATE
            return
        if self.state is ControlState.SEND_PRESTATE_ACK:
            self.state = ControlState.WAIT_OPERATOR_EVENT
            return
        if self.state is ControlState.SEND_AUTHORITY_ACK:
            self.state = ControlState.SEND_LOCAL_EOF
            return
        raise CandidateError("control local-frame order differs")

    def remote_eof(self) -> None:
        require(self.state is ControlState.WAIT_REMOTE_EOF, "control remote EOF differs")
        self.state = ControlState.SEND_AUTHORITY_ACK

    def local_eof(self) -> None:
        require(self.state is ControlState.SEND_LOCAL_EOF, "control local EOF differs")
        self.state = ControlState.CLOSED


class ResultState(enum.Enum):
    WAIT_HELLO = "WAIT_HELLO"
    WAIT_PAYLOAD = "WAIT_PAYLOAD"
    WAIT_REMOTE_EOF = "WAIT_REMOTE_EOF"
    VALIDATED = "VALIDATED"
    CLOSED_ZERO_BYTES = "CLOSED_ZERO_BYTES"


class ResultTranscript:
    """Pure model of one result, remote EOF, and zero-byte local close."""

    def __init__(self) -> None:
        self.state = ResultState.WAIT_HELLO
        self.consumed = False

    def hello(self, raw: bytes) -> dict[str, Any]:
        require(self.state is ResultState.WAIT_HELLO, "result hello order differs")
        frame = decode_frame(
            raw,
            channel=Channel.RESULT,
            kind=Kind.HELLO,
            sequence=1,
            maximum=4096,
        )
        self.consumed = True
        self.state = ResultState.WAIT_PAYLOAD
        return frame.body

    def payload(self, raw: bytes, *, maximum: int) -> dict[str, Any]:
        require(self.state is ResultState.WAIT_PAYLOAD, "result payload order differs")
        require(raw.startswith(RESULT_PAYLOAD_MAGIC), "result payload magic differs")
        offset = len(RESULT_PAYLOAD_MAGIC)
        require(len(raw) >= offset + 8, "result length is truncated")
        length = struct.unpack(">Q", raw[offset : offset + 8])[0]
        body = raw[offset + 8 :]
        require(0 < length <= maximum and len(body) == length, "result length differs")
        value = parse_canonical(body, maximum=maximum)
        require(isinstance(value, dict), "result is not an object")
        self.state = ResultState.WAIT_REMOTE_EOF
        return value

    def remote_eof(self) -> None:
        require(self.state is ResultState.WAIT_REMOTE_EOF, "result EOF order differs")
        self.state = ResultState.VALIDATED

    def local_close(self, outbound: bytes) -> None:
        require(self.state is ResultState.VALIDATED, "result close order differs")
        require(outbound == b"", "result server sent an unauthorized byte")
        self.state = ResultState.CLOSED_ZERO_BYTES


def _contains_future_event(value: Any) -> bool:
    forbidden = {"operator_event", "operator_event_identity", "observation_authority"}
    if isinstance(value, dict):
        return any(
            key in forbidden or _contains_future_event(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_contains_future_event(item) for item in value)
    return False
