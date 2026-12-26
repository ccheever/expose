#!/usr/bin/env python3
"""Build a freestanding guest and verify its serial protocol and exit."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import re
import shutil
import struct
import subprocess
from threading import Timer

ROOT = Path(__file__).resolve().parent
TARGET = "aarch64-unknown-none-softfloat"
IMAGE = ROOT / "target" / TARGET / "release" / "virt"
QEMU = [
    "qemu-system-aarch64", "-machine", "virt-8.2,virtualization=off",
    "-cpu", "cortex-a53", "-smp", "1", "-m", "128M",
    "-accel", "tcg", "-icount", "shift=0",
    "-nodefaults", "-display", "none", "-monitor", "none", "-serial", "stdio",
    "-no-reboot", "-kernel", str(IMAGE),
]


@contextmanager
def process(command):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        timer = Timer(10, child.kill)
        timer.start()
        try:
            yield child
            if child.wait() != 0 or child.stdout.read(1):
                raise RuntimeError(f"unexpected exit or trailing output from {command[0]}")
        finally:
            timer.cancel()
            if child.poll() is None:
                child.kill()


def line(child, wanted=None):
    raw = child.stdout.readline(128)
    if not raw.endswith(b"\n"):
        raise RuntimeError(f"incomplete line from {child.args[0]}: {raw!r}")
    actual = raw[:-1].decode("ascii")
    if wanted is not None and actual != wanted:
        raise RuntimeError(f"expected {wanted!r}, received {actual!r}")
    print(actual)
    return actual


def send(child, data):
    child.stdin.write(data)
    child.stdin.flush()


# @ref LLP 0170#one-delegated-action — only the permitted request reaches Exact
def exercise(peer=None, *, delegate=True, ack=True):
    thread, other, epoch = map(int, line(peer).split()) if peer else (31, 82, 9)
    with process(QEMU) as vm:
        line(vm, "Expose2-Astra virt EL1")
        send(vm, struct.pack("<IIII", thread, other, epoch, thread if delegate else 0))
        line(vm, f"observe {thread} {other} {epoch}")
        line(vm, f"denied {other} {epoch}")
        line(vm, f"denied {thread} {epoch ^ 1}")
        if delegate:
            request = line(vm, f"invoke {thread} {epoch}")
            if peer:
                send(peer, (request + "\n").encode("ascii"))
                line(peer, "committed")
            send(vm, bytes([ack]))
            if not ack:
                line(vm, "delivery unconfirmed")
                return
        else:
            line(vm, f"denied {thread} {epoch}")
        line(vm, f"denied {thread} {epoch}")
        line(vm, "EL0 kernel read blocked")
        metrics = re.fullmatch(r"calls=5 virtual_ticks=([0-9]+)", line(vm))
        if not metrics or not 0 < int(metrics[1]) <= 64:
            raise RuntimeError("five-call virtual instruction budget exceeded or missing")


def cargo(directory, *args):
    subprocess.run(["cargo", *args], cwd=directory, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exact", action="store_true", help="also drive a local Exact runner")
    args = parser.parse_args()
    if not shutil.which(QEMU[0]):
        parser.error("install qemu-system-aarch64 with virt-8.2 support (see expose2-astra/README.md)")
    checkout = ROOT.parents[1] / "exact"
    if args.exact and not (checkout / "contract/cli/Cargo.toml").is_file():
        parser.error(f"--exact requires the sibling Exact checkout at {checkout}")
    cargo(ROOT, "test", "--locked", "--lib")
    cargo(ROOT, "build", "--locked", "--release", "--features", "virt", "--bin",
          "virt", "--target", TARGET, "--target-dir", ROOT / "target")
    print("Observation-only fixture")
    exercise(delegate=False)
    print("Fixture with negative acknowledgement")
    exercise(ack=False)
    print("Fixture with successful acknowledgement")
    exercise()
    if args.exact:
        # Select the toolchain of the sibling Exact checkout.
        host = ROOT / "exact"
        cargo(checkout, "build", "--locked",
              "--manifest-path", host / "Cargo.toml", "--target-dir", host / "target")
        print("Exact host with a fresh Contract session")
        with process([host / "target/debug/expose2-astra-exact"]) as peer:
            exercise(peer)
        print("Exact confirmed Thread muted and Other alerts on")
    print("Expose2-Astra virt checks passed")


if __name__ == "__main__":
    main()
