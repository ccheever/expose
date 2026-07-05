#!/usr/bin/env python3
# @ref LLP 0129#headless-analyzer-helper - selected capture without Packetry GUI.
"""Headless selected Cynthion analyzer capture helper.

Packetry 0.5.0 is the supported viewer and decoder, but its normal capture
path is GUI-only. This helper keeps a narrower, explicit path for unattended
or semi-attended evidence collection when more than one Cynthion is attached:
list analyzers, dry-run a selected capture, or capture raw USB 2.0 packets into
a pcap file that Packetry can later open.

The script never starts capture unless ``capture --execute`` is provided.
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


GSG_VENDOR_ID = 0x1D50
USB_ANALYZER_PRODUCT_ID = 0x615B
ANALYZER_CLASS = 0xFF
ANALYZER_SUBCLASS = 0x10
ANALYZER_PROTOCOL = 0x01
ANALYZER_ENDPOINT = 0x81
READ_LEN = 0x4000
PCAP_MAGIC_NANOSECOND = 0xA1B23C4D
LINKTYPE_USB_2_0 = 288
TEST_DEVICE_VENDOR_ID = 0x1209
TEST_DEVICE_PRODUCT_ID = 0x000A

SPEED_BITS = {
    "auto": 0,
    "low": 1,
    "full": 2,
    "high": 3,
}

SPEED_MASKS = {
    "auto": 0b0001,
    "low": 0b0010,
    "full": 0b0100,
    "high": 0b1000,
}

SPEED_DESCRIPTIONS = {
    "auto": "automatic speed selection",
    "low": "Low Speed (1.5 Mbps)",
    "full": "Full Speed (12 Mbps)",
    "high": "High Speed (480 Mbps)",
}

TEST_ENDPOINTS = {
    "low": 0x83,
    "full": 0x82,
    "high": 0x81,
}

TEST_READ_LENGTHS = {
    "low": 64,
    "full": 512,
    "high": 4096,
}

EVENT_DESCRIPTIONS = {
    1: "Capture stopped by request",
    2: "Capture stopped due to full buffer",
    3: "Capture stopped due to an error",
    4: "Capture started at High Speed (480 Mbps)",
    5: "Capture started at Full Speed (12 Mbps)",
    6: "Capture started at Low Speed (1.5 Mbps)",
    7: "Capture started with automatic speed selection",
    8: "Speed changed to High Speed (480 Mbps)",
    9: "Speed changed to Full Speed (12 Mbps)",
    10: "Speed changed to Low Speed (1.5 Mbps)",
    11: "Speed changed to automatic selection",
    12: "SE0 line state detected",
    13: "Chirp J state detected",
    14: "Chirp K state detected",
    15: "Chirp SE1 state detected",
    16: "Low Speed idle state detected",
    17: "Low Speed resume state detected",
    18: "Full Speed idle state detected",
    19: "Full Speed resume state detected",
    20: "Invalid SE1 line state detected",
    21: "VBUS voltage became invalid",
    22: "VBUS voltage became valid",
    23: "Device attached at Low Speed",
    24: "Device attached at Full Speed",
    25: "Bus reset",
    26: "Device HS chirp validated",
    27: "Host HS chirp validated",
    28: "Bus entered suspend",
    29: "Resume signal detected",
    30: "Low Speed keepalive detected",
}


@dataclass(frozen=True)
class AnalyzerInterface:
    number: int
    alternate: int
    protocol: int
    endpoint: int


@dataclass(frozen=True)
class AnalyzerRef:
    bus: int
    address: int
    serial: str
    product: str
    device_version: int
    interface: AnalyzerInterface | None

    @property
    def hardware(self) -> str:
        major = self.device_version >> 8
        minor = self.device_version & 0xFF
        return f"r{major}.{minor}"


def import_usb():
    try:
        import usb.core
        import usb.util
    except ImportError as exc:
        raise SystemExit(
            "pyusb is required; run this with "
            "~/expose-build/tools/cynthion-venv/bin/python"
        ) from exc
    return usb.core, usb.util


def usb_string(usb_util, device, index: int | None) -> str:
    if not index:
        return ""
    try:
        return usb_util.get_string(device, index) or ""
    except Exception:
        return ""


def find_analyzer_interface(device) -> AnalyzerInterface | None:
    for config in device:
        for interface in config:
            if (
                int(interface.bInterfaceClass) == ANALYZER_CLASS
                and int(interface.bInterfaceSubClass) == ANALYZER_SUBCLASS
            ):
                endpoint = ANALYZER_ENDPOINT
                for ep in interface:
                    if int(ep.bEndpointAddress) == ANALYZER_ENDPOINT:
                        endpoint = int(ep.bEndpointAddress)
                return AnalyzerInterface(
                    number=int(interface.bInterfaceNumber),
                    alternate=int(interface.bAlternateSetting),
                    protocol=int(interface.bInterfaceProtocol),
                    endpoint=endpoint,
                )
    return None


def iter_analyzers() -> Iterable[tuple[AnalyzerRef, object]]:
    usb_core, usb_util = import_usb()
    devices = usb_core.find(
        find_all=True,
        idVendor=GSG_VENDOR_ID,
        idProduct=USB_ANALYZER_PRODUCT_ID,
    )
    for device in devices or []:
        ref = AnalyzerRef(
            bus=getattr(device, "bus", -1),
            address=getattr(device, "address", -1),
            serial=usb_string(usb_util, device, getattr(device, "iSerialNumber", None)),
            product=usb_string(usb_util, device, getattr(device, "iProduct", None)),
            device_version=int(getattr(device, "bcdDevice", 0)),
            interface=find_analyzer_interface(device),
        )
        yield ref, device


def print_analyzers() -> int:
    found = False
    for ref, _device in sorted(iter_analyzers(), key=lambda item: (item[0].bus, item[0].address)):
        found = True
        if ref.interface:
            iface = (
                f"interface={ref.interface.number} alt={ref.interface.alternate} "
                f"protocol={ref.interface.protocol} endpoint=0x{ref.interface.endpoint:02x}"
            )
            mode = "analyzer"
        else:
            iface = "interface=-"
            mode = "unsupported"
        print(
            f"mode={mode} bus={ref.bus} address={ref.address} "
            f"serial={ref.serial or '-'} product={ref.product or '-'} "
            f"hardware={ref.hardware} {iface}"
        )
    if not found:
        print("no Cynthion analyzer devices found")
        return 1
    return 0


def select_analyzer(serial: str | None, bus: int | None, address: int | None):
    matches = []
    for ref, device in iter_analyzers():
        if serial and ref.serial != serial:
            continue
        if bus is not None and ref.bus != bus:
            continue
        if address is not None and ref.address != address:
            continue
        matches.append((ref, device))

    if not matches:
        raise SystemExit("no matching Cynthion analyzer found")
    if len(matches) > 1:
        lines = [f"bus={ref.bus} address={ref.address} serial={ref.serial}" for ref, _ in matches]
        raise SystemExit("selection is ambiguous:\n" + "\n".join(lines))

    ref, device = matches[0]
    if not ref.interface:
        raise SystemExit("matching Cynthion does not expose a supported analyzer interface")
    if ref.interface.protocol > ANALYZER_PROTOCOL:
        raise SystemExit(
            "analyzer gateware is newer than this helper supports: "
            f"protocol {ref.interface.protocol}"
        )
    if ref.interface.protocol < ANALYZER_PROTOCOL:
        raise SystemExit(
            "analyzer gateware is older than this helper supports: "
            f"protocol {ref.interface.protocol}"
        )
    return ref, device


def read_register(device, interface: AnalyzerInterface, request: int) -> int:
    value = device.ctrl_transfer(
        bmRequestType=0xC1,
        bRequest=request,
        wValue=0,
        wIndex=interface.number,
        data_or_wLength=64,
        timeout=1000,
    )
    if len(value) != 1:
        raise RuntimeError(f"request {request} returned {len(value)} bytes, expected 1")
    return int(value[0])


def write_register(device, interface: AnalyzerInterface, request: int, value: int) -> None:
    device.ctrl_transfer(
        bmRequestType=0x41,
        bRequest=request,
        wValue=value,
        wIndex=interface.number,
        data_or_wLength=[],
        timeout=1000,
    )


def supported_speeds(mask: int) -> list[str]:
    return [speed for speed, bit in SPEED_MASKS.items() if mask & bit]


def set_speed_bits(state: int, speed: str) -> int:
    state &= ~(0b11 << 1)
    state |= SPEED_BITS[speed] << 1
    return state


def set_capture_enabled(state: int, enabled: bool) -> int:
    return (state | 0x01) if enabled else (state & ~0x01)


def apply_power(state: int, power: str) -> int:
    if power == "preserve":
        return state

    state |= 0x80
    state &= ~(0x08 | 0x10 | 0x20 | 0x40)
    if power == "target-c":
        state |= 0x08
    elif power == "control":
        state |= 0x10
    elif power == "aux":
        state |= 0x20
    elif power == "off":
        state |= 0x40
    else:
        raise ValueError(power)
    return state


def clk_to_ns(clk_cycles: int) -> int:
    return (clk_cycles // 3) * 50 + (0, 16, 33)[clk_cycles % 3]


class StreamParser:
    def __init__(self):
        self.buffer = bytearray()
        self.padding_due = False
        self.total_clk_cycles = 0

    def append(self, data: bytes) -> None:
        self.buffer.extend(data)

    def parse_available(self):
        while True:
            event = self._next_event()
            if event is None:
                return
            yield event

    def _update_cycle_count(self) -> int:
        delta = int.from_bytes(self.buffer[2:4], "big")
        self.total_clk_cycles += delta
        return clk_to_ns(self.total_clk_cycles)

    def _next_event(self):
        if self.padding_due:
            if not self.buffer:
                return None
            del self.buffer[0]
            self.padding_due = False

        while True:
            if len(self.buffer) < 4:
                return None
            if self.buffer[0] != 0xFF:
                break
            event_code = self.buffer[1]
            timestamp_ns = self._update_cycle_count()
            del self.buffer[:4]
            description = EVENT_DESCRIPTIONS.get(event_code)
            if description is None:
                continue
            return ("event", timestamp_ns, event_code, description)

        packet_len = int.from_bytes(self.buffer[0:2], "big")
        if len(self.buffer) <= 4 + packet_len:
            return None
        timestamp_ns = self._update_cycle_count()
        del self.buffer[:4]
        if packet_len % 2 == 1:
            self.padding_due = True
        packet = bytes(self.buffer[:packet_len])
        del self.buffer[:packet_len]
        return ("packet", timestamp_ns, packet)


class PcapWriter:
    def __init__(self, path: Path):
        self.path = path
        self.handle = path.open("wb")
        self.handle.write(
            struct.pack(
                "<IHHIIII",
                PCAP_MAGIC_NANOSECOND,
                2,
                4,
                0,
                0,
                0xFFFF,
                LINKTYPE_USB_2_0,
            )
        )

    def add_packet(self, timestamp_ns: int, packet: bytes) -> None:
        ts_sec = timestamp_ns // 1_000_000_000
        ts_nsec = timestamp_ns % 1_000_000_000
        self.handle.write(
            struct.pack("<IIII", ts_sec, ts_nsec, len(packet), len(packet))
        )
        self.handle.write(packet)

    def close(self) -> None:
        self.handle.flush()
        os.fsync(self.handle.fileno())
        self.handle.close()


class CaptureRecorder:
    def __init__(self, writer: PcapWriter, event_limit: int):
        self.parser = StreamParser()
        self.writer = writer
        self.event_limit = event_limit
        self.packet_count = 0
        self.event_counts: dict[str, int] = {}
        self.first_events: list[str] = []
        self.errors: list[str] = []

    def add_chunk(self, chunk: bytes) -> None:
        self.parser.append(chunk)
        for item in self.parser.parse_available():
            if item[0] == "packet":
                _kind, timestamp_ns, packet = item
                self.writer.add_packet(timestamp_ns, packet)
                self.packet_count += 1
            else:
                _kind, timestamp_ns, _code, description = item
                self.event_counts[description] = self.event_counts.get(description, 0) + 1
                if len(self.first_events) < self.event_limit:
                    self.first_events.append(f"{timestamp_ns}ns {description}")


def read_capture_until_stopped(device, endpoint: int, recorder: CaptureRecorder, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        try:
            chunk = device.read(endpoint, READ_LEN, timeout=100)
        except Exception as exc:
            if exc.__class__.__name__ == "USBTimeoutError":
                continue
            recorder.errors.append(f"{exc.__class__.__name__}: {exc}")
            stop_event.set()
            return
        recorder.add_chunk(bytes(chunk))


def claim_interface(device, interface: AnalyzerInterface) -> None:
    try:
        if device.is_kernel_driver_active(interface.number):
            device.detach_kernel_driver(interface.number)
    except (NotImplementedError, OSError):
        pass
    import_usb()[1].claim_interface(device, interface.number)
    if interface.alternate:
        device.set_interface_altsetting(
            interface=interface.number,
            alternate_setting=interface.alternate,
        )


def release_interface(device, interface: AnalyzerInterface) -> None:
    try:
        import_usb()[1].release_interface(device, interface.number)
    except Exception:
        pass


def configure_test_device(device, interface: AnalyzerInterface, speed: str | None) -> None:
    value = 0
    if speed is not None:
        value = 0x01 | (SPEED_BITS[speed] << 1)
    write_register(device, interface, 3, value)


def test_device_keys() -> set[tuple[int, int]]:
    usb_core, _usb_util = import_usb()
    devices = usb_core.find(
        find_all=True,
        idVendor=TEST_DEVICE_VENDOR_ID,
        idProduct=TEST_DEVICE_PRODUCT_ID,
    )
    return {
        (getattr(device, "bus", -1), getattr(device, "address", -1))
        for device in devices or []
    }


def wait_for_test_device(previous: set[tuple[int, int]], timeout_s: float):
    usb_core, _usb_util = import_usb()
    deadline = time.monotonic() + timeout_s
    fallback = None
    while time.monotonic() < deadline:
        devices = list(
            usb_core.find(
                find_all=True,
                idVendor=TEST_DEVICE_VENDOR_ID,
                idProduct=TEST_DEVICE_PRODUCT_ID,
            )
            or []
        )
        new_devices = [
            device
            for device in devices
            if (getattr(device, "bus", -1), getattr(device, "address", -1)) not in previous
        ]
        if len(new_devices) == 1:
            return new_devices[0]
        if len(new_devices) > 1:
            raise RuntimeError("multiple new Cynthion analyzer test devices appeared")
        if len(devices) == 1 and not previous:
            fallback = devices[0]
        time.sleep(0.1)
    if fallback is not None:
        return fallback
    raise RuntimeError("timed out waiting for selected analyzer test device")


def read_test_device(device, speed: str) -> bytes:
    endpoint = TEST_ENDPOINTS[speed]
    length = TEST_READ_LENGTHS[speed]
    try:
        device.set_configuration()
    except Exception:
        pass
    try:
        if device.is_kernel_driver_active(0):
            device.detach_kernel_driver(0)
    except (NotImplementedError, OSError):
        pass
    usb_util = import_usb()[1]
    usb_util.claim_interface(device, 0)
    try:
        return bytes(device.read(endpoint, length, timeout=5000))
    finally:
        try:
            usb_util.release_interface(device, 0)
        except Exception:
            pass


def dry_run_capture(args, ref: AnalyzerRef, state: int, speeds: list[str], protocol_minor: int) -> int:
    if args.speed not in speeds:
        raise SystemExit(
            f"selected speed {args.speed!r} is not supported; supported={','.join(speeds)}"
        )
    start_state = apply_power(set_capture_enabled(set_speed_bits(state, args.speed), True), args.power)
    stop_state = set_capture_enabled(start_state, False)
    print(
        f"selected analyzer bus={ref.bus} address={ref.address} serial={ref.serial} "
        f"hardware={ref.hardware} protocol=1.{protocol_minor}"
    )
    print(f"supported_speeds={','.join(speeds)}")
    print(f"dry-run: would capture speed={args.speed} ({SPEED_DESCRIPTIONS[args.speed]})")
    print(f"dry-run: would write output={args.output}")
    print(f"dry-run: start_state=0x{start_state:02x} stop_state=0x{stop_state:02x} power={args.power}")
    print("dry-run: no capture control request was sent")
    return 0


def run_capture(args) -> int:
    ref, device = select_analyzer(args.serial, args.bus, args.address)
    interface = ref.interface
    assert interface is not None

    claim_interface(device, interface)
    writer = None
    state = 0
    try:
        state = read_register(device, interface, 0)
        speeds = supported_speeds(read_register(device, interface, 2))
        protocol_minor = read_register(device, interface, 4)

        if not args.execute:
            return dry_run_capture(args, ref, state, speeds, protocol_minor)

        if args.speed not in speeds:
            raise SystemExit(
                f"selected speed {args.speed!r} is not supported; supported={','.join(speeds)}"
            )

        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)

        start_state = apply_power(set_capture_enabled(set_speed_bits(state, args.speed), True), args.power)
        stop_state = set_capture_enabled(start_state, False)
        parser = StreamParser()
        writer = PcapWriter(output)
        packet_count = 0
        event_counts: dict[str, int] = {}
        first_events: list[str] = []
        deadline = time.monotonic() + args.duration

        print(
            f"selected analyzer bus={ref.bus} address={ref.address} serial={ref.serial} "
            f"hardware={ref.hardware} protocol=1.{protocol_minor}"
        )
        print(f"supported_speeds={','.join(speeds)}")
        print(f"capture starting speed={args.speed} duration_s={args.duration:.3f} output={output}")
        write_register(device, interface, 1, start_state)
        try:
            while time.monotonic() < deadline:
                timeout_ms = max(50, min(1000, int((deadline - time.monotonic()) * 1000)))
                try:
                    chunk = device.read(interface.endpoint, READ_LEN, timeout=timeout_ms)
                except Exception as exc:
                    if exc.__class__.__name__ == "USBTimeoutError":
                        continue
                    raise
                parser.append(bytes(chunk))
                for item in parser.parse_available():
                    if item[0] == "packet":
                        _kind, timestamp_ns, packet = item
                        writer.add_packet(timestamp_ns, packet)
                        packet_count += 1
                    else:
                        _kind, timestamp_ns, _code, description = item
                        event_counts[description] = event_counts.get(description, 0) + 1
                        if len(first_events) < args.event_limit:
                            first_events.append(f"{timestamp_ns}ns {description}")
        finally:
            write_register(device, interface, 1, stop_state)

        writer.close()
        writer = None
        print(f"capture stopped packets={packet_count} pcap={output}")
        if first_events:
            print("first_events:")
            for line in first_events:
                print(f"  {line}")
        if event_counts:
            print("event_counts:")
            for description, count in sorted(event_counts.items()):
                print(f"  {count} {description}")
        return 0
    finally:
        if writer:
            writer.close()
        release_interface(device, interface)


def print_capture_summary(recorder: CaptureRecorder, output: Path) -> None:
    print(f"capture stopped packets={recorder.packet_count} pcap={output}")
    if recorder.first_events:
        print("first_events:")
        for line in recorder.first_events:
            print(f"  {line}")
    if recorder.event_counts:
        print("event_counts:")
        for description, count in sorted(recorder.event_counts.items()):
            print(f"  {count} {description}")
    if recorder.errors:
        print("capture_errors:")
        for error in recorder.errors:
            print(f"  {error}")


def run_aux_test(args) -> int:
    ref, device = select_analyzer(args.serial, args.bus, args.address)
    interface = ref.interface
    assert interface is not None

    claim_interface(device, interface)
    writer = None
    stop_event: threading.Event | None = None
    reader_thread: threading.Thread | None = None
    try:
        state = read_register(device, interface, 0)
        speeds = supported_speeds(read_register(device, interface, 2))
        protocol_minor = read_register(device, interface, 4)

        if args.capture_speed not in speeds:
            raise SystemExit(
                f"selected capture speed {args.capture_speed!r} is not supported; "
                f"supported={','.join(speeds)}"
            )

        start_state = apply_power(
            set_capture_enabled(set_speed_bits(state, args.capture_speed), True),
            "preserve",
        )
        stop_state = set_capture_enabled(start_state, False)
        output = Path(args.output)

        print(
            f"selected analyzer bus={ref.bus} address={ref.address} serial={ref.serial} "
            f"hardware={ref.hardware} protocol=1.{protocol_minor}"
        )
        print(f"supported_speeds={','.join(speeds)}")

        if not args.execute:
            print(
                f"dry-run: would run AUX test device at test_speed={args.test_speed} "
                f"capture_speed={args.capture_speed}"
            )
            print(f"dry-run: would write output={output}")
            print(f"dry-run: start_state=0x{start_state:02x} stop_state=0x{stop_state:02x} power=preserve")
            print("dry-run: no analyzer or AUX test-device control request was sent")
            return 0

        output.parent.mkdir(parents=True, exist_ok=True)

        configure_test_device(device, interface, None)
        time.sleep(0.2)
        previous_test_devices = test_device_keys()

        writer = PcapWriter(output)
        recorder = CaptureRecorder(writer, args.event_limit)
        stop_event = threading.Event()
        reader_thread = threading.Thread(
            target=read_capture_until_stopped,
            args=(device, interface.endpoint, recorder, stop_event),
            daemon=True,
        )

        print(
            f"aux-test starting capture_speed={args.capture_speed} "
            f"test_speed={args.test_speed} output={output}"
        )
        write_register(device, interface, 1, start_state)
        reader_thread.start()

        aux_error = None
        test_bytes = b""
        test_device_key = None
        try:
            configure_test_device(device, interface, args.test_speed)
            test_device = wait_for_test_device(previous_test_devices, args.enumeration_timeout)
            test_device_key = (
                getattr(test_device, "bus", -1),
                getattr(test_device, "address", -1),
            )
            print(f"test_device bus={test_device_key[0]} address={test_device_key[1]}")
            test_bytes = read_test_device(test_device, args.test_speed)
            print(f"test_read endpoint=0x{TEST_ENDPOINTS[args.test_speed]:02x} bytes={len(test_bytes)}")
            time.sleep(args.post_read_capture)
        except Exception as exc:
            aux_error = f"{exc.__class__.__name__}: {exc}"
        finally:
            configure_test_device(device, interface, None)
            time.sleep(0.1)
            write_register(device, interface, 1, stop_state)
            if stop_event is not None:
                stop_event.set()
            if reader_thread is not None:
                reader_thread.join(timeout=2.0)

        writer.close()
        writer = None
        print_capture_summary(recorder, output)
        if aux_error:
            print(f"aux_test_error: {aux_error}", file=sys.stderr)
            return 1
        if recorder.errors:
            return 1
        if len(test_bytes) != TEST_READ_LENGTHS[args.test_speed]:
            print(
                f"test_read_incomplete expected={TEST_READ_LENGTHS[args.test_speed]} "
                f"actual={len(test_bytes)}",
                file=sys.stderr,
            )
            return 1
        if recorder.packet_count == 0:
            print("capture_empty: AUX test device read succeeded but no analyzer packets were decoded", file=sys.stderr)
            return 1
        return 0
    finally:
        try:
            configure_test_device(device, interface, None)
        except Exception:
            pass
        if writer:
            writer.close()
        release_interface(device, interface)


def self_test() -> int:
    parser = StreamParser()
    parser.append(bytes([0xFF, 25, 0x00, 0x03]))
    parser.append(bytes([0x00, 0x03, 0x00, 0x03, 0x2D, 0x4B, 0xD2, 0x00]))
    parser.append(bytes([0xFF, 1, 0x00, 0x03]))
    events = list(parser.parse_available())
    expected = [
        ("event", 50, 25, "Bus reset"),
        ("packet", 100, b"\x2d\x4b\xd2"),
        ("event", 150, 1, "Capture stopped by request"),
    ]
    if events != expected:
        print(f"unexpected parser result: {events!r}", file=sys.stderr)
        return 1
    print("self-test passed")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="list Cynthion analyzer devices")
    subparsers.add_parser("self-test", help="run parser/writer unit self-test")

    capture = subparsers.add_parser("capture", help="capture from a selected analyzer")
    capture.add_argument("--serial", help="analyzer USB serial / flash UID")
    capture.add_argument("--bus", type=int, help="USB bus number")
    capture.add_argument("--address", type=int, help="USB device address")
    capture.add_argument("--speed", choices=tuple(SPEED_BITS), default="auto")
    capture.add_argument("--duration", type=float, default=5.0)
    capture.add_argument("--output", required=True, help="pcap output path")
    capture.add_argument("--power", choices=("preserve", "target-c", "control", "aux", "off"), default="preserve")
    capture.add_argument("--event-limit", type=int, default=20)
    capture.add_argument("--execute", action="store_true")

    aux = subparsers.add_parser("aux-test", help="capture selected analyzer AUX test-device traffic")
    aux.add_argument("--serial", help="analyzer USB serial / flash UID")
    aux.add_argument("--bus", type=int, help="USB bus number")
    aux.add_argument("--address", type=int, help="USB device address")
    aux.add_argument("--capture-speed", choices=tuple(SPEED_BITS), default="auto")
    aux.add_argument("--test-speed", choices=("high", "full", "low"), default="high")
    aux.add_argument("--output", required=True, help="pcap output path")
    aux.add_argument("--enumeration-timeout", type=float, default=5.0)
    aux.add_argument("--post-read-capture", type=float, default=0.25)
    aux.add_argument("--event-limit", type=int, default=30)
    aux.add_argument("--execute", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "list":
        return print_analyzers()
    if args.command == "self-test":
        return self_test()
    if args.command == "capture":
        return run_capture(args)
    if args.command == "aux-test":
        return run_aux_test(args)
    raise SystemExit(f"unknown command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
