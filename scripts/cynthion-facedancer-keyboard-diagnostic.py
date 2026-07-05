#!/usr/bin/env python3
# @ref LLP 0129#use-case-c-facedancer-diagnostic-keyboard - log host enumeration milestones.
"""Run a selected Cynthion as a Facedancer diagnostic USB keyboard.

This is intentionally separate from the stock Facedancer entry point because
the installed Facedancer/Cynthion stack autodetects the first Cynthion it can
open. This wrapper lets an operator select the Moondancer/Facedancer device by
USB serial after `scripts/cynthion-run-selected.py run facedancer --execute`.

By default the script only prints the emulated keyboard descriptor and exits.
Use `--execute` to connect the emulated keyboard to the target host.
"""

from __future__ import annotations

import argparse
import asyncio
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


GSG_VENDOR_ID = 0x1D50
CYNTHION_PRODUCT_ID = 0x615B


@dataclass(frozen=True)
class UsbDeviceRef:
    bus: int
    address: int
    serial: str
    product: str
    interface_subclasses: tuple[int, ...]

    @property
    def is_moondancer(self) -> bool:
        return 0x20 in self.interface_subclasses


class DiagnosticKeyboard:
    """Small event recorder around Facedancer's stock keyboard device."""

    def __init__(self, log_path: Path | None = None):
        import facedancer.devices.keyboard as keyboard_module

        from facedancer.devices.keyboard import USBKeyboardDevice
        from facedancer.magic import use_inner_classes_automatically

        base = USBKeyboardDevice
        base_configuration = base.KeyboardConfiguration._target_type
        base_interface = base_configuration.KeyboardInterface._target_type
        base_endpoint = base_interface.KeyEventEndpoint._target_type
        base_hid_descriptor = base_interface.HIDDescriptor._target_type
        recorder = self
        boot_report_descriptor = bytes.fromhex(
            "05 01 09 06 a1 01"
            "05 07 19 e0 29 e7 15 00 25 01 75 01 95 08 81 02"
            "95 01 75 08 81 01"
            "95 05 75 01 05 08 19 01 29 05 91 02"
            "95 01 75 03 91 01"
            "95 06 75 08 15 00 25 65 05 07 19 00 29 65 81 00"
            "c0"
        )

        @use_inner_classes_automatically
        class RecordingKeyboardDevice(base):
            name = "Expose diagnostic keyboard"
            product_string = "Expose Diagnostic Keyboard"

            class KeyboardConfiguration(base_configuration):
                max_power = 100
                self_powered = False
                supports_remote_wakeup = False

                class KeyboardInterface(base_interface):
                    # @ref LLP 0129#use-case-c-facedancer-diagnostic-keyboard - start with a conservative boot keyboard descriptor.
                    subclass_number = 1
                    protocol_number = 1

                    class KeyEventEndpoint(base_endpoint):
                        max_packet_size = 8

                    class HIDDescriptor(base_hid_descriptor):
                        raw = (
                            b"\x09\x21\x11\x01\x00\x01\x22"
                            + len(boot_report_descriptor).to_bytes(2, "little")
                        )

                    class ReportDescriptor(keyboard_module.HIDReportDescriptor):
                        number = 0
                        raw = boot_report_descriptor

            def __post_init__(self):
                super().__post_init__()
                self._recorder = recorder

            def _generate_hid_report(self) -> bytes:
                scancodes = list(self.active_keys)[:6]
                scancodes.extend([0] * (6 - len(scancodes)))
                return bytes([int(self.modifiers), 0, *scancodes])

            def handle_bus_reset(self):
                self._recorder.record("bus_reset")
                return super().handle_bus_reset()

            def handle_request(self, request):
                before_configuration = self.configuration.number if self.configuration else None
                self._recorder.record(
                    "control_request",
                    request_type=str(request.type),
                    recipient=str(request.recipient),
                    number=str(request.number),
                    value=str(request.value),
                    index=str(request.index),
                    length=str(request.length),
                    direction=str(request.get_direction()),
                )
                handled = super().handle_request(request)
                after_configuration = self.configuration.number if self.configuration else None
                if before_configuration != after_configuration:
                    self._recorder.record(
                        "configuration_changed",
                        before=str(before_configuration),
                        after=str(after_configuration),
                    )
                return handled

            def handle_data_requested(self, endpoint):
                self._recorder.record("interrupt_in_poll", endpoint=str(endpoint.number))
                return super().handle_data_requested(endpoint)

        self.device = RecordingKeyboardDevice()
        if not self.device.configurations:
            raise RuntimeError("diagnostic keyboard has no USB configurations")
        self.log_path = log_path
        self.events: list[str] = []

    def record(self, event: str, **fields: str) -> None:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        suffix = " ".join(f"{key}={value}" for key, value in sorted(fields.items()))
        line = f"{stamp} {event}" + (f" {suffix}" if suffix else "")
        self.events.append(line)
        print(line, flush=True)
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")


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


def interface_subclasses(device) -> tuple[int, ...]:
    subclasses: list[int] = []
    for config in device:
        for interface in config:
            subclasses.append(int(interface.bInterfaceSubClass))
    return tuple(subclasses)


def iter_cynthion_devices() -> Iterable[tuple[UsbDeviceRef, object]]:
    usb_core, usb_util = import_usb()
    devices = usb_core.find(
        find_all=True,
        idVendor=GSG_VENDOR_ID,
        idProduct=CYNTHION_PRODUCT_ID,
    )
    for device in devices or []:
        ref = UsbDeviceRef(
            bus=getattr(device, "bus", -1),
            address=getattr(device, "address", -1),
            serial=usb_string(usb_util, device, getattr(device, "iSerialNumber", None)),
            product=usb_string(usb_util, device, getattr(device, "iProduct", None)),
            interface_subclasses=interface_subclasses(device),
        )
        yield ref, device


def print_devices() -> int:
    found = False
    for ref, _device in sorted(iter_cynthion_devices(), key=lambda item: (item[0].bus, item[0].address)):
        found = True
        subclasses = ",".join(f"0x{value:02x}" for value in ref.interface_subclasses)
        mode = "moondancer" if ref.is_moondancer else "other"
        print(
            f"mode={mode} bus={ref.bus} address={ref.address} "
            f"serial={ref.serial or '-'} product={ref.product or '-'} "
            f"interface_subclasses={subclasses or '-'}"
        )
    if not found:
        print("no Cynthion devices found")
        return 1
    return 0


def iter_usb_descriptors(descriptor: bytes):
    offset = 0
    while offset < len(descriptor):
        if offset + 2 > len(descriptor):
            yield offset, descriptor[offset:], "truncated-header"
            return
        length = descriptor[offset]
        descriptor_type = descriptor[offset + 1]
        if length < 2:
            yield offset, descriptor[offset:], "invalid-length"
            return
        chunk = descriptor[offset : offset + length]
        if len(chunk) != length:
            yield offset, chunk, "truncated"
            return
        yield offset, chunk, f"type=0x{descriptor_type:02x}"
        offset += length


def print_descriptor_dump() -> int:
    recorder = DiagnosticKeyboard()
    device = recorder.device

    descriptors = [
        ("device", bytes(device.get_descriptor())),
        ("configuration[0]", bytes(device.get_configuration_descriptor(0))),
    ]

    for configuration in device.configurations.values():
        for interface in configuration.interfaces.values():
            for (descriptor_type, descriptor_number), descriptor in sorted(
                interface.requestable_descriptors.items(),
                key=lambda item: (int(item[0][0]), item[0][1]),
            ):
                name = (
                    f"interface[{interface.number}:{interface.alternate}]"
                    f"/requestable[type=0x{int(descriptor_type):02x},number={descriptor_number}]"
                )
                descriptors.append((name, bytes(descriptor.raw)))

    for name, descriptor in descriptors:
        print(f"{name}: len={len(descriptor)} hex={descriptor.hex()}")
        if "/requestable[type=0x22" not in name:
            for offset, chunk, status in iter_usb_descriptors(descriptor):
                print(f"  @{offset:03d} len={len(chunk)} {status} {chunk.hex()}")
    return 0


def select_moondancer(serial: str | None, bus: int | None, address: int | None):
    matches = []
    for ref, _device in iter_cynthion_devices():
        if not ref.is_moondancer:
            continue
        if serial and ref.serial != serial:
            continue
        if bus is not None and ref.bus != bus:
            continue
        if address is not None and ref.address != address:
            continue
        matches.append(ref)

    if not matches:
        raise SystemExit("no matching Moondancer/Facedancer Cynthion found")
    if len(matches) > 1:
        lines = [f"bus={ref.bus} address={ref.address} serial={ref.serial}" for ref in matches]
        raise SystemExit("selection is ambiguous:\n" + "\n".join(lines))
    return matches[0]


async def type_after_delay(device, text: str, delay_s: float) -> None:
    await asyncio.sleep(delay_s)
    await device.type_string(text)


async def stop_after_timeout(timeout_s: float) -> None:
    from facedancer.errors import EndEmulation

    await asyncio.sleep(timeout_s)
    raise EndEmulation(f"diagnostic timeout reached after {timeout_s:.1f}s")


def run_keyboard(args) -> int:
    from cynthion import Cynthion
    from facedancer.backends.moondancer import MoondancerApp

    recorder = DiagnosticKeyboard(log_path=Path(args.log) if args.log else None)

    if args.print_only:
        print(recorder.device)
        return 0

    ref = select_moondancer(args.serial, args.bus, args.address)
    print(
        f"selected Moondancer bus={ref.bus} address={ref.address} "
        f"serial={ref.serial} product={ref.product}"
    )

    if not args.execute:
        print("dry-run: would connect diagnostic keyboard")
        return 0

    board = Cynthion(address=ref.address)
    recorder.device.backend = MoondancerApp(device=board, verbose=args.verbose)

    coroutines = [stop_after_timeout(args.timeout)]
    if args.type_text:
        coroutines.append(type_after_delay(recorder.device, args.type_text, args.type_delay))

    recorder.device.emulate(*coroutines)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="list Cynthion devices and interface modes")
    subparsers.add_parser("descriptors", help="print the diagnostic keyboard descriptors")

    run_parser = subparsers.add_parser("keyboard", help="run the diagnostic keyboard")
    run_parser.add_argument("--serial", help="Moondancer USB serial / flash UID")
    run_parser.add_argument("--bus", type=int, help="USB bus number")
    run_parser.add_argument("--address", type=int, help="USB device address")
    run_parser.add_argument("--timeout", type=float, default=30.0)
    run_parser.add_argument("--verbose", type=int, default=4)
    run_parser.add_argument("--log", help="path to append milestone logs")
    run_parser.add_argument("--type-text", help="text to type after connection")
    run_parser.add_argument("--type-delay", type=float, default=5.0)
    run_parser.add_argument("--print-only", action="store_true")
    run_parser.add_argument("--execute", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "list":
        return print_devices()
    if args.command == "descriptors":
        return print_descriptor_dump()
    if args.command == "keyboard":
        return run_keyboard(args)
    raise SystemExit(f"unknown command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
