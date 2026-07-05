#!/usr/bin/env python3
# @ref LLP 0129#first-setup-checklist - target one known Cynthion.
"""Run a Cynthion bitstream on a selected attached unit.

The Cynthion 0.2.4 CLI used on the build machine does not expose a serial
selector for ``cynthion run``. This wrapper keeps the dangerous part explicit:
it lists attached Cynthions by USB serial, and it requires ``--execute`` before
requesting Apollo handoff or loading a bitstream.

Run with the build-machine venv Python, for example:

    ~/expose-build/tools/cynthion-venv/bin/python \
      scripts/cynthion-run-selected.py list
"""

from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from typing import Iterable


GSG_VENDOR_ID = 0x1D50
USB_ANALYZER_PRODUCT_ID = 0x615B
APOLLO_PRODUCT_ID = 0x615C


@dataclass(frozen=True)
class UsbDeviceRef:
    vendor_id: int
    product_id: int
    bus: int
    address: int
    serial: str
    product: str

    @property
    def mode(self) -> str:
        if self.product_id == USB_ANALYZER_PRODUCT_ID:
            return "analyzer"
        if self.product_id == APOLLO_PRODUCT_ID:
            return "apollo"
        return "unknown"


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


def iter_cynthion_devices() -> Iterable[tuple[UsbDeviceRef, object]]:
    usb_core, usb_util = import_usb()
    for product_id in (USB_ANALYZER_PRODUCT_ID, APOLLO_PRODUCT_ID):
        devices = usb_core.find(
            find_all=True,
            idVendor=GSG_VENDOR_ID,
            idProduct=product_id,
        )
        for device in devices or []:
            ref = UsbDeviceRef(
                vendor_id=GSG_VENDOR_ID,
                product_id=product_id,
                bus=getattr(device, "bus", -1),
                address=getattr(device, "address", -1),
                serial=usb_string(usb_util, device, getattr(device, "iSerialNumber", None)),
                product=usb_string(usb_util, device, getattr(device, "iProduct", None)),
            )
            yield ref, device


def print_devices() -> int:
    found = False
    for ref, _device in sorted(
        iter_cynthion_devices(),
        key=lambda item: (item[0].mode, item[0].bus, item[0].address),
    ):
        found = True
        print(
            "mode={mode} vendor={vendor:04x} product_id={product_id:04x} "
            "bus={bus} address={address} serial={serial} product={product}".format(
                mode=ref.mode,
                vendor=ref.vendor_id,
                product_id=ref.product_id,
                bus=ref.bus,
                address=ref.address,
                serial=ref.serial or "-",
                product=ref.product or "-",
            )
        )
    if not found:
        print("no Cynthion analyzer or Apollo Debugger devices found")
        return 1
    return 0


def find_device(mode: str, serial: str | None):
    matches = [
        (ref, device)
        for ref, device in iter_cynthion_devices()
        if ref.mode == mode and (serial is None or ref.serial == serial)
    ]
    if not matches:
        label = f"{mode} serial {serial}" if serial else mode
        raise SystemExit(f"no matching Cynthion {label} found")
    if len(matches) > 1:
        lines = [f"{ref.mode} bus={ref.bus} address={ref.address} serial={ref.serial}" for ref, _ in matches]
        raise SystemExit("selection is ambiguous:\n" + "\n".join(lines))
    return matches[0]


def wait_for_apollo(serial: str | None, timeout_s: float):
    deadline = time.monotonic() + timeout_s
    while True:
        matches = [
            (ref, device)
            for ref, device in iter_cynthion_devices()
            if ref.mode == "apollo" and (serial is None or ref.serial == serial)
        ]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise SystemExit("multiple Apollo Debugger devices matched; provide --hardware-serial")
        if time.monotonic() >= deadline:
            label = f" serial {serial}" if serial else ""
            raise SystemExit(f"timed out waiting for Apollo Debugger{label}")
        time.sleep(0.25)


def handoff_to_apollo(flash_uid: str | None, hardware_serial: str | None, execute: bool):
    try:
        from apollo_fpga import ApolloDebugger
    except ImportError as exc:
        raise SystemExit(
            "apollo-fpga is required; run this with "
            "~/expose-build/tools/cynthion-venv/bin/python"
        ) from exc

    try:
        ref, apollo_device = find_device("apollo", hardware_serial)
        print(f"using existing Apollo Debugger bus={ref.bus} address={ref.address} serial={ref.serial}")
        return ApolloDebugger(device=apollo_device)
    except SystemExit:
        pass

    ref, analyzer_device = find_device("analyzer", flash_uid)
    print(f"selected analyzer bus={ref.bus} address={ref.address} flash_uid={ref.serial}")

    if not execute:
        print("dry-run: would request analyzer-to-Apollo handoff")
        if hardware_serial:
            print(f"dry-run: would wait for Apollo hardware_serial={hardware_serial}")
        return None

    ApolloDebugger._request_handoff(analyzer_device)
    apollo_ref, apollo_device = wait_for_apollo(hardware_serial, timeout_s=5.0)
    print(
        "Apollo handoff complete: "
        f"bus={apollo_ref.bus} address={apollo_ref.address} serial={apollo_ref.serial}"
    )
    return ApolloDebugger(device=apollo_device)


def run_target(args) -> int:
    if args.target in ("analyzer", "facedancer") and not args.flash_uid and not args.hardware_serial:
        raise SystemExit("provide --flash-uid and/or --hardware-serial")

    device = handoff_to_apollo(args.flash_uid, args.hardware_serial, args.execute)
    if not args.execute:
        print(f"dry-run: would run target bitstream {args.target!r}")
        return 0

    from cynthion.commands.util import (
        find_cynthion_asset,
        find_cynthion_bitstream,
        flash_soc_firmware,
        run_bitstream,
    )

    if args.target == "analyzer":
        run_bitstream(device, find_cynthion_bitstream(device, "analyzer.bit"))
    elif args.target == "facedancer":
        flash_soc_firmware(device, find_cynthion_asset("moondancer.bin"))
        run_bitstream(device, find_cynthion_bitstream(device, "facedancer.bit"))
    else:
        raise SystemExit(f"unsupported target: {args.target}")

    print(f"ran {args.target} on selected Cynthion")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="list attached analyzer/Apollo devices")

    run_parser = subparsers.add_parser("run", help="run a bitstream on one selected Cynthion")
    run_parser.add_argument("target", choices=("analyzer", "facedancer"))
    run_parser.add_argument(
        "--flash-uid",
        help="analyzer-mode USB serial / flash UID, for example 2a3a4adf30c460de",
    )
    run_parser.add_argument(
        "--hardware-serial",
        help="Apollo Debugger hardware serial, for example ZQOKKKKMGJJVCIBAEA3FSOQN74",
    )
    run_parser.add_argument(
        "--execute",
        action="store_true",
        help="actually request handoff and load the selected bitstream",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "list":
        return print_devices()
    if args.command == "run":
        return run_target(args)
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
