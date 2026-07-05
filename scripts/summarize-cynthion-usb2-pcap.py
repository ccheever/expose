#!/usr/bin/env python3
# @ref LLP 0129#headless-analyzer-helper - summarize raw USB 2.0 pcap evidence without Packetry GUI.
"""Summarize Cynthion LINKTYPE_USB_2_0 pcap captures.

The headless Cynthion analyzer helper writes raw USB packet records. This
script decodes just enough USB 2.0 packet structure to audit interrupt keyboard
captures: PID counts, token address/endpoint counts, DATA payload uniqueness,
and nonzero DATA payload samples grouped under the preceding token.
"""

from __future__ import annotations

import argparse
import collections
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


PCAP_MAGIC_NANO_LE = 0xA1B23C4D
PCAP_MAGIC_MICRO_LE = 0xA1B2C3D4
LINKTYPE_USB_2_0 = 288

PID_NAMES = {
    0xE1: "OUT",
    0x69: "IN",
    0x2D: "SETUP",
    0xC3: "DATA0",
    0x4B: "DATA1",
    0xD2: "ACK",
    0x5A: "NAK",
    0x1E: "STALL",
    0x96: "NYET",
}


@dataclass(frozen=True)
class Record:
    time_s: float
    data: bytes


@dataclass(frozen=True)
class Token:
    name: str
    address: int
    endpoint: int
    crc5: int
    crc5_valid: bool
    time_s: float


def read_pcap(path: Path) -> list[Record]:
    raw = path.read_bytes()
    if len(raw) < 24:
        raise ValueError(f"{path}: too short for a pcap global header")

    magic, _major, _minor, _tz, _sigfigs, _snaplen, linktype = struct.unpack(
        "<IHHIIII", raw[:24]
    )
    if magic not in (PCAP_MAGIC_NANO_LE, PCAP_MAGIC_MICRO_LE):
        raise ValueError(f"{path}: unsupported pcap magic 0x{magic:08x}")
    if linktype != LINKTYPE_USB_2_0:
        raise ValueError(f"{path}: expected linktype {LINKTYPE_USB_2_0}, got {linktype}")

    denominator = 1_000_000_000 if magic == PCAP_MAGIC_NANO_LE else 1_000_000
    records: list[Record] = []
    offset = 24
    while offset + 16 <= len(raw):
        ts_sec, ts_frac, included_len, _original_len = struct.unpack(
            "<IIII", raw[offset : offset + 16]
        )
        offset += 16
        packet = raw[offset : offset + included_len]
        if len(packet) != included_len:
            raise ValueError(f"{path}: truncated packet at offset {offset}")
        offset += included_len
        records.append(Record(ts_sec + ts_frac / denominator, packet))
    return records


def pid_name(packet: bytes) -> str:
    if not packet:
        return "EMPTY"
    return PID_NAMES.get(packet[0], f"0x{packet[0]:02x}")


def decode_token(packet: bytes, time_s: float) -> Token | None:
    name = pid_name(packet)
    if name not in {"IN", "OUT", "SETUP"} or len(packet) != 3:
        return None
    value = packet[1] | (packet[2] << 8)
    token_bits = value & 0x7FF
    transmitted_crc = (value >> 11) & 0x1F
    return Token(
        name=name,
        address=value & 0x7F,
        endpoint=(value >> 7) & 0x0F,
        crc5=transmitted_crc,
        crc5_valid=crc5_usb(token_bits) == transmitted_crc,
        time_s=time_s,
    )


def data_payload(packet: bytes) -> bytes:
    if pid_name(packet) not in {"DATA0", "DATA1"}:
        return b""
    if len(packet) < 3:
        return b""
    return packet[1:-2]


def data_crc16(packet: bytes) -> int | None:
    if pid_name(packet) not in {"DATA0", "DATA1"} or len(packet) < 3:
        return None
    return packet[-2] | (packet[-1] << 8)


def crc5_usb(token_bits: int) -> int:
    crc = 0x1F
    for bit_index in range(11):
        feedback = (crc & 0x01) ^ ((token_bits >> bit_index) & 0x01)
        crc >>= 1
        if feedback:
            crc ^= 0x14
        crc &= 0x1F
    return crc ^ 0x1F


def crc16_usb(payload: bytes) -> int:
    crc = 0xFFFF
    for byte in payload:
        crc ^= byte
        for _bit_index in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
            crc &= 0xFFFF
    return crc ^ 0xFFFF


def summarize(records: Iterable[Record]) -> dict[str, object]:
    records = list(records)
    lengths = collections.Counter(len(record.data) for record in records)
    pids = collections.Counter(pid_name(record.data) for record in records)
    token_counts: collections.Counter[tuple[str, int, int]] = collections.Counter()
    token_crc_counts: collections.Counter[str] = collections.Counter()
    data_by_token: dict[tuple[str, int, int], collections.Counter[bytes]] = collections.defaultdict(collections.Counter)
    data_crc_counts: collections.Counter[str] = collections.Counter()
    nonzero_samples: list[tuple[float, tuple[str, int, int], str, bytes, bytes]] = []

    current_token: Token | None = None
    for record in records:
        token = decode_token(record.data, record.time_s)
        if token is not None:
            current_token = token
            token_counts[(token.name, token.address, token.endpoint)] += 1
            token_crc_counts["valid" if token.crc5_valid else "invalid"] += 1
            continue

        payload = data_payload(record.data)
        if current_token is None or pid_name(record.data) not in {"DATA0", "DATA1"}:
            continue

        observed_crc = data_crc16(record.data)
        expected_crc = crc16_usb(payload)
        data_crc_counts["valid" if observed_crc == expected_crc else "invalid"] += 1

        key = (current_token.name, current_token.address, current_token.endpoint)
        data_by_token[key][payload] += 1
        if payload and any(payload):
            nonzero_samples.append(
                (current_token.time_s, key, pid_name(record.data), payload, record.data)
            )

    duration_s = 0.0
    if len(records) >= 2:
        duration_s = records[-1].time_s - records[0].time_s

    return {
        "record_count": len(records),
        "duration_s": duration_s,
        "lengths": lengths,
        "pids": pids,
        "token_counts": token_counts,
        "token_crc_counts": token_crc_counts,
        "data_by_token": data_by_token,
        "data_crc_counts": data_crc_counts,
        "nonzero_samples": nonzero_samples,
    }


def print_summary(path: Path, max_payloads: int, max_nonzero: int) -> None:
    summary = summarize(read_pcap(path))
    print(f"pcap={path}")
    print(f"records={summary['record_count']} duration_s={summary['duration_s']:.9f}")

    print("packet_lengths:")
    for length, count in summary["lengths"].most_common():
        print(f"  len={length} count={count}")

    print("pid_counts:")
    for name, count in summary["pids"].most_common():
        print(f"  {name} {count}")

    print("token_counts:")
    for (name, address, endpoint), count in sorted(summary["token_counts"].items()):
        print(f"  {name} addr={address} endpoint={endpoint} count={count}")

    print("crc_status:")
    print(
        "  token_crc5 "
        f"valid={summary['token_crc_counts'].get('valid', 0)} "
        f"invalid={summary['token_crc_counts'].get('invalid', 0)}"
    )
    print(
        "  data_crc16 "
        f"valid={summary['data_crc_counts'].get('valid', 0)} "
        f"invalid={summary['data_crc_counts'].get('invalid', 0)}"
    )

    print("data_payloads_by_token:")
    for key, counter in sorted(summary["data_by_token"].items()):
        name, address, endpoint = key
        print(
            f"  {name} addr={address} endpoint={endpoint} "
            f"unique={len(counter)} total={sum(counter.values())}"
        )
        for payload, count in counter.most_common(max_payloads):
            print(f"    {payload.hex() or '<zero-length>'} count={count}")

    nonzero_samples = summary["nonzero_samples"]
    print(f"nonzero_data_payloads={len(nonzero_samples)}")
    for time_s, (name, address, endpoint), data_pid, payload, raw in nonzero_samples[:max_nonzero]:
        print(
            f"  t={time_s:.9f} token={name} addr={address} endpoint={endpoint} "
            f"data_pid={data_pid} payload={payload.hex()} raw={raw.hex()}"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcap", nargs="+", type=Path)
    parser.add_argument("--max-payloads", type=int, default=8)
    parser.add_argument("--max-nonzero", type=int, default=40)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    for index, path in enumerate(args.pcap):
        if index:
            print()
        print_summary(path, args.max_payloads, args.max_nonzero)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
