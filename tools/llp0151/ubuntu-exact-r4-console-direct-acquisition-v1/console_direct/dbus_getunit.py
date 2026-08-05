"""Exact pure D-Bus codec for one query-only systemd ``GetUnit`` exchange.

The byte codec is re-expressed from the separately host-fixtured A1 prototype.
This tranche deliberately does not implement live AF_UNIX transport: the
SO_PEERCRED/PID1, private-socket inode/mount, and commissioned server-GUID
joins are still unresolved and therefore fail closed.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import struct
from typing import Any, Protocol, Sequence

from .common import CandidateError, is_exact_int, require, require_execution_disabled


MANAGER_PATH = "/org/freedesktop/systemd1"
MANAGER_INTERFACE = "org.freedesktop.systemd1.Manager"
GET_UNIT_MEMBER = "GetUnit"
NO_SUCH_UNIT_ERROR = "org.freedesktop.systemd1.NoSuchUnit"
REQUEST_SERIAL = 1
AUTH_LINE_LIMIT = 256
HEADER_FIELDS_LIMIT = 8192
BODY_LIMIT = 4096
MESSAGE_LIMIT = 16384

_DBUS_LITTLE_ENDIAN = ord("l")
_DBUS_METHOD_CALL = 1
_DBUS_ERROR = 3
_DBUS_PROTOCOL_VERSION = 1
_HEADER_PATH = 1
_HEADER_INTERFACE = 2
_HEADER_MEMBER = 3
_HEADER_ERROR_NAME = 4
_HEADER_REPLY_SERIAL = 5
_HEADER_SENDER = 7
_HEADER_SIGNATURE = 8
_HEADER_UNIX_FDS = 9
_UNIT_RE = re.compile(r"^[A-Za-z0-9_.:@+-]{1,255}\\.(?:service|scope|socket|target)$")


class DBusProtocolError(CandidateError):
    """A direct-D-Bus framing or query-only policy rejection."""


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise DBusProtocolError(message)


def _align(offset: int, alignment: int) -> int:
    return (offset + alignment - 1) & ~(alignment - 1)


def _zero_padding(raw: bytes, start: int, end: int, label: str) -> None:
    _need(start <= end <= len(raw), f"{label}: padding bounds")
    _need(not any(raw[start:end]), f"{label}: nonzero padding")


def validate_unit(unit: Any, allowed_units: Sequence[str]) -> bytes:
    # @ref LLP 0152#direct-systemd-query — The encoder has no method or unit
    # selector outside the commissioned allowlist.
    _need(type(unit) is str, "unit must be str")
    _need(
        isinstance(allowed_units, (tuple, list))
        and allowed_units
        and list(allowed_units) == sorted(set(allowed_units)),
        "unit allowlist differs",
    )
    _need(unit in allowed_units, "unit is not commissioned")
    _need(_UNIT_RE.fullmatch(unit) is not None, "unit syntax differs")
    encoded = unit.encode("ascii", "strict")
    _need(b"\x00" not in encoded, "unit contains NUL")
    return encoded


def encode_auth_external(uid: int) -> bytes:
    _need(type(uid) is int, "uid must be int")
    _need(0 <= uid <= 0xFFFFFFFF, "uid out of range")
    identity = str(uid).encode("ascii")
    frame = b"\x00AUTH EXTERNAL " + identity.hex().encode("ascii") + b"\r\n"
    _need(len(frame) <= AUTH_LINE_LIMIT, "authentication frame too long")
    return frame


def validate_auth_ok(line: bytes, *, expected_server_guid: str) -> str:
    _need(type(line) is bytes and len(line) == 37, "authentication OK length")
    _need(
        line.startswith(b"OK ") and line.endswith(b"\r\n"),
        "authentication was not exact OK",
    )
    guid = line[3:-2]
    _need(
        len(guid) == 32 and all(byte in b"0123456789abcdef" for byte in guid),
        "authentication server GUID syntax",
    )
    observed = guid.decode("ascii")
    _need(observed == expected_server_guid, "authentication server GUID differs")
    return observed


def _append_padding(buffer: bytearray, alignment: int) -> None:
    target = _align(len(buffer), alignment)
    buffer.extend(b"\x00" * (target - len(buffer)))


def _append_string(buffer: bytearray, value: str) -> None:
    raw = value.encode("utf-8", "strict")
    _need(b"\x00" not in raw, "D-Bus string contains NUL")
    _append_padding(buffer, 4)
    buffer.extend(struct.pack("<I", len(raw)))
    buffer.extend(raw)
    buffer.append(0)


def _append_signature(buffer: bytearray, value: str) -> None:
    raw = value.encode("ascii", "strict")
    _need(0 < len(raw) <= 255, "D-Bus signature length")
    _need(b"\x00" not in raw, "D-Bus signature contains NUL")
    buffer.append(len(raw))
    buffer.extend(raw)
    buffer.append(0)


def _append_header_field(
    buffer: bytearray,
    code: int,
    contained_signature: str,
    value: str | int,
) -> None:
    _append_padding(buffer, 8)
    buffer.append(code)
    _append_signature(buffer, contained_signature)
    if contained_signature in ("s", "o"):
        _need(isinstance(value, str), "D-Bus string field type differs")
        _append_string(buffer, value)
    elif contained_signature == "g":
        _need(isinstance(value, str), "D-Bus signature field type differs")
        _append_signature(buffer, value)
    elif contained_signature == "u":
        _need(is_exact_int(value, 0) and value <= 0xFFFFFFFF, "uint32 field differs")
        _append_padding(buffer, 4)
        buffer.extend(struct.pack("<I", value))
    else:
        raise DBusProtocolError("unsupported header-field contained signature")


def encode_get_unit_call(
    unit: str,
    *,
    allowed_units: Sequence[str],
    serial: int = REQUEST_SERIAL,
) -> bytes:
    validate_unit(unit, allowed_units)
    _need(type(serial) is int and serial == REQUEST_SERIAL, "request serial differs")

    body = bytearray()
    _append_string(body, unit)

    fields = bytearray()
    _append_header_field(fields, _HEADER_PATH, "o", MANAGER_PATH)
    _append_header_field(fields, _HEADER_INTERFACE, "s", MANAGER_INTERFACE)
    _append_header_field(fields, _HEADER_MEMBER, "s", GET_UNIT_MEMBER)
    _append_header_field(fields, _HEADER_SIGNATURE, "g", "s")

    fixed = struct.pack(
        "<BBBBIII",
        _DBUS_LITTLE_ENDIAN,
        _DBUS_METHOD_CALL,
        0,
        _DBUS_PROTOCOL_VERSION,
        len(body),
        serial,
        len(fields),
    )
    message = bytearray(fixed)
    message.extend(fields)
    _append_padding(message, 8)
    message.extend(body)
    _need(len(message) <= MESSAGE_LIMIT, "request message too long")
    return bytes(message)


def _read_uint32(
    raw: bytes,
    position: int,
    end: int,
    label: str,
) -> tuple[int, int]:
    aligned = _align(position, 4)
    _zero_padding(raw, position, aligned, label)
    _need(aligned + 4 <= end, f"{label}: truncated uint32")
    return struct.unpack_from("<I", raw, aligned)[0], aligned + 4


def _read_string(
    raw: bytes,
    position: int,
    end: int,
    label: str,
    limit: int,
) -> tuple[str, int]:
    length, position = _read_uint32(raw, position, end, label)
    _need(length <= limit, f"{label}: string too long")
    terminator = position + length
    _need(terminator < end, f"{label}: truncated string")
    _need(raw[terminator] == 0, f"{label}: missing NUL")
    value_raw = raw[position:terminator]
    _need(b"\x00" not in value_raw, f"{label}: embedded NUL")
    try:
        value = value_raw.decode("utf-8", "strict")
    except UnicodeDecodeError as exc:
        raise DBusProtocolError(f"{label}: invalid UTF-8") from exc
    return value, terminator + 1


def _read_signature(
    raw: bytes,
    position: int,
    end: int,
    label: str,
) -> tuple[str, int]:
    _need(position < end, f"{label}: truncated signature length")
    length = raw[position]
    _need(0 < length <= 32, f"{label}: signature length")
    start = position + 1
    terminator = start + length
    _need(terminator < end, f"{label}: truncated signature")
    _need(raw[terminator] == 0, f"{label}: missing signature NUL")
    value_raw = raw[start:terminator]
    _need(b"\x00" not in value_raw, f"{label}: embedded signature NUL")
    try:
        value = value_raw.decode("ascii", "strict")
    except UnicodeDecodeError as exc:
        raise DBusProtocolError(f"{label}: invalid signature ASCII") from exc
    return value, terminator + 1


def _parse_header_fields(raw: bytes) -> dict[int, Any]:
    end = len(raw)
    position = 0
    parsed: dict[int, Any] = {}
    expected_types = {
        _HEADER_ERROR_NAME: "s",
        _HEADER_REPLY_SERIAL: "u",
        _HEADER_SIGNATURE: "g",
    }
    while position < end:
        aligned = _align(position, 8)
        _need(aligned < end, "header fields: trailing padding")
        _zero_padding(raw, position, aligned, "header fields")
        position = aligned
        code = raw[position]
        position += 1
        _need(
            code not in {_HEADER_SENDER, _HEADER_UNIX_FDS},
            "header fields: sender/fd unresolved or forbidden",
        )
        _need(code in expected_types, "header fields: unknown or forbidden field")
        _need(code not in parsed, "header fields: duplicate field")
        contained, position = _read_signature(
            raw,
            position,
            end,
            "header field variant",
        )
        _need(contained == expected_types[code], "header field: wrong variant type")
        if contained == "s":
            value, position = _read_string(raw, position, end, "error name", 255)
        elif contained == "u":
            value, position = _read_uint32(raw, position, end, "reply serial")
        elif contained == "g":
            value, position = _read_signature(raw, position, end, "body signature")
        else:
            raise DBusProtocolError("header field: impossible contained type")
        parsed[code] = value
    _need(
        set(parsed) == {_HEADER_ERROR_NAME, _HEADER_REPLY_SERIAL, _HEADER_SIGNATURE},
        "header fields: incomplete exact set",
    )
    return parsed


def validate_no_such_unit_reply(
    raw: bytes,
    *,
    unit: str,
    allowed_units: Sequence[str],
    request_serial: int = REQUEST_SERIAL,
) -> dict[str, Any]:
    """Validate one complete, exact error reply already bounded by transport."""

    validate_unit(unit, allowed_units)
    _need(type(raw) is bytes and 16 <= len(raw) <= MESSAGE_LIMIT, "reply size differs")
    fixed = raw[:16]
    _need(fixed[0] == _DBUS_LITTLE_ENDIAN, "reply is not little-endian")
    (
        _endian,
        message_type,
        flags,
        version,
        body_length,
        response_serial,
        fields_length,
    ) = struct.unpack("<BBBBIII", fixed)
    _need(message_type == _DBUS_ERROR, "reply is not an error")
    _need(flags == 0, "reply flags differ")
    _need(version == _DBUS_PROTOCOL_VERSION, "protocol version differs")
    _need(response_serial != 0, "response serial is zero")
    _need(fields_length <= HEADER_FIELDS_LIMIT, "header fields too large")
    _need(body_length <= BODY_LIMIT, "body too large")
    header_end = 16 + fields_length
    body_start = _align(header_end, 8)
    total_length = body_start + body_length
    _need(total_length == len(raw), "reply is truncated or has trailing bytes")
    _zero_padding(raw, header_end, body_start, "message header")
    fields = _parse_header_fields(raw[16:header_end])
    body = raw[body_start:]

    _need(fields[_HEADER_ERROR_NAME] == NO_SUCH_UNIT_ERROR, "error name differs")
    _need(fields[_HEADER_REPLY_SERIAL] == request_serial, "reply serial differs")
    _need(fields[_HEADER_SIGNATURE] == "s", "error-body signature differs")
    text, body_position = _read_string(body, 0, len(body), "error body", BODY_LIMIT)
    _need(body_position == len(body), "error body has trailing bytes")
    expected_text = f"Unit {unit} not loaded."
    _need(text == expected_text, "NoSuchUnit text names another unit")
    request = encode_get_unit_call(
        unit,
        allowed_units=allowed_units,
        serial=request_serial,
    )
    return {
        "error_name": NO_SUCH_UNIT_ERROR,
        "error_text": text,
        "manager_mutation": "NONE",
        "method": GET_UNIT_MEMBER,
        "reply_serial": request_serial,
        "request_sha256": hashlib.sha256(request).hexdigest(),
        "response_serial": response_serial,
        "sender_policy": "ABSENT_PENDING_COMMISSIONED_V255_CONTRACT",
        "unit": unit,
    }


class UnitAbsenceQuery(Protocol):
    """Collector-facing interface; implementations may only prove absence."""

    def query_absent(self, unit: str) -> dict[str, Any]:
        ...


@dataclass(frozen=True)
class DirectPrivateBusTransport:
    """Fail-closed placeholder for the later reviewed live private-bus path."""

    allowed_units: tuple[str, ...]
    bus_path: str = "/run/systemd/private"
    expected_server_guid: str = "UNCOMMISSIONED_REVIEW_REQUIRED_DO_NOT_EXECUTE"

    def query_absent(self, unit: str) -> dict[str, Any]:
        # @ref LLP 0152#hard-disable-and-activation-boundary — Peercred/PID1,
        # bus inode/mount, server GUID, and live v255 fixtures are unresolved.
        require_execution_disabled()
        raise DBusProtocolError("unreachable unreviewed private-bus transport")

