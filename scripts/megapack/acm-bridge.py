#!/usr/bin/env python3
"""Own one phone's stage0 ACM console for a whole megapack session.

The megapack image talks over a single CDC ACM console. This bridge is the
only reader: it appends everything to a log, and when the Wi-Fi stage asks for
credentials it injects the rung-13 V2/V3 config frame (built in memory from a
mode-0600 file; only the derived PMK crosses the wire, and nothing secret is
logged). It runs on macOS (/dev/cu.usbmodem*) and Linux (/dev/ttyACM*).

@ref LLP 0157#13-wi-fi-with-visible-data — same EXPOSE_RUNG13_CONFIG_V2 frame (V3 adds the SAE passphrase)
and acknowledgement markers as the proven N-PINK rung-13 runner.
"""

from __future__ import annotations

import argparse
import re
import errno
import fcntl
import glob
import hashlib
import os
import pathlib
import secrets
import select
import stat
import struct
import sys
import termios
import time
from datetime import datetime, timezone

# The image announces the frame version it accepts. V3 (megapack WIFI2) also
# carries the passphrase so WPA3-SAE hotspots work; V2 carries only the PMK.
CONFIG_MARKERS = {
    3: b"EXPOSE rung13 event=config_wait protocol=EXPOSE_RUNG13_CONFIG_V3",
    2: b"EXPOSE rung13 event=config_wait protocol=EXPOSE_RUNG13_CONFIG_V2",
}
CONFIG_ACCEPTED_MARKER = b"EXPOSE rung13 event=config_accepted "
CONFIG_SEND_LIMIT = 6
CONFIG_RETRY_SECONDS = 0.75
DEVICE_GLOBS = ("/dev/cu.usbmodem*", "/dev/ttyACM*")
SESSION_READY_MARKER = b"session=interactive-ready target=lab"
# Once the lab payload has ended, stage0 returns to its control loop and polls
# the console every tick for status|reboot|panic; "reboot" reboots to stock
# Android at once instead of idling out the control window.
CONTROL_TICK_MARKER = b"EXPOSE stage0 tick="


def timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def config_frame(path: pathlib.Path, version: int) -> bytearray:
    status = path.stat()
    if not stat.S_ISREG(status.st_mode) or status.st_uid != os.getuid() or status.st_mode & 0o077:
        raise SystemExit("credential file must be a user-owned regular file with mode 0600")
    content = path.read_bytes()
    if not content.endswith(b"\n"):
        raise SystemExit("credential file must end with a newline")
    lines = content[:-1].split(b"\n")
    if len(lines) != 2:
        raise SystemExit("credential file must contain exactly an SSID line and a passphrase line")
    ssid, passphrase = lines
    if not 1 <= len(ssid) <= 32 or any(byte in ssid for byte in b"\r\x00"):
        raise SystemExit("SSID must be 1..32 bytes")
    if passphrase:
        if not 8 <= len(passphrase) <= 63 or any(byte < 0x20 or byte > 0x7E for byte in passphrase):
            raise SystemExit("passphrase must be empty or 8..63 printable ASCII bytes")
        security = b"wpa2-wpa3" if version == 3 else b"wpa2"
        credential = hashlib.pbkdf2_hmac("sha1", passphrase, ssid, 4096, 32).hex().encode()
        sae_password = passphrase.hex().encode()
    else:
        security = b"open"
        credential = b"-"
        sae_password = b"-"
    fields = [b"EXPOSE_RUNG13_CONFIG_V%d" % version, ssid.hex().encode(), security, credential]
    if version == 3:
        fields.append(sae_password)
    frame = bytearray(b" ".join((
        *fields,
        b"1.1.1.1",
        b"443",
        secrets.token_hex(32).encode(),
        hashlib.sha256(ssid).hexdigest().encode(),
    )) + b"\n")
    return frame


def find_acm(preexisting: set[str]) -> str | None:
    for pattern in DEVICE_GLOBS:
        for device in sorted(glob.glob(pattern)):
            if device not in preexisting:
                return device
    return None


def set_raw(fd: int) -> None:
    attributes = termios.tcgetattr(fd)
    attributes[0] = 0
    attributes[1] = 0
    attributes[2] = attributes[2] | termios.CLOCAL | termios.CREAD
    attributes[3] = 0
    attributes[6][termios.VMIN] = 0
    attributes[6][termios.VTIME] = 1
    termios.tcsetattr(fd, termios.TCSANOW, attributes)
    fcntl.ioctl(fd, termios.TIOCMBIS, struct.pack("I", termios.TIOCM_DTR | termios.TIOCM_RTS))


def write_all(fd: int, payload: bytes) -> None:
    offset = 0
    while offset < len(payload):
        try:
            offset += os.write(fd, payload[offset:])
        except (InterruptedError, BlockingIOError):
            select.select([], [fd], [], 0.5)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--credentials", type=pathlib.Path)
    parser.add_argument("--ignore-device", action="append", default=[])
    parser.add_argument("--seconds", type=int, default=3600)
    parser.add_argument("--reboot-after-session", action="store_true")
    parser.add_argument("--echo", help="regex; matching console lines are printed to stdout")
    args = parser.parse_args()
    if not 30 <= args.seconds <= 4 * 3600:
        parser.error("--seconds must be in 30..14400")

    frames = {v: config_frame(args.credentials, v) for v in CONFIG_MARKERS} if args.credentials else {}
    preexisting = set(args.ignore_device)
    deadline = time.monotonic() + args.seconds
    fd = -1
    device = None
    recent = bytearray()
    accepted = False
    attempts = 0
    next_send = 0.0
    echo = re.compile(args.echo.encode()) if args.echo else None
    pending_line = bytearray()
    session_seen = False
    session_ticks = 0
    reboot_sent_at = 0.0

    with open(args.log, "ab", buffering=0) as log:
        def note(text: str) -> None:
            log.write(f"event={text} timestamp_utc={timestamp()}\n".encode())

        note(f"bridge_begin credentials={'yes' if frames else 'no'}")
        while time.monotonic() < deadline:
            if fd < 0:
                device = find_acm(preexisting)
                if device is None:
                    time.sleep(0.25)
                    continue
                try:
                    fd = os.open(device, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK | os.O_CLOEXEC)
                    fcntl.ioctl(fd, termios.TIOCEXCL)
                    set_raw(fd)
                except OSError:
                    if fd >= 0:
                        os.close(fd)
                    fd = -1
                    time.sleep(0.25)
                    continue
                note(f"acm_open device={device}")
            try:
                if frames and not accepted and CONFIG_ACCEPTED_MARKER in recent:
                    accepted = True
                    for pending in frames.values():
                        pending[:] = b"\x00" * len(pending)
                    note("wifi_config_acknowledged credential_erased=yes")
                wanted = next((v for v, marker in CONFIG_MARKERS.items() if marker in recent), None)
                if (frames and not accepted and wanted and attempts < CONFIG_SEND_LIMIT
                        and time.monotonic() >= next_send):
                    attempts += 1
                    write_all(fd, frames[wanted])
                    note(f"wifi_config_sent version={wanted} credential_logged=no attempt={attempts}")
                    next_send = time.monotonic() + CONFIG_RETRY_SECONDS
                ready, _, _ = select.select([fd], [], [], 0.5)
                if not ready:
                    continue
                chunk = os.read(fd, 4096)
                if not chunk:
                    raise OSError(errno.ENODEV, "ACM disconnected")
                log.write(chunk)
                if echo:
                    pending_line.extend(chunk)
                    *lines, rest = bytes(pending_line).split(b"\n")
                    pending_line[:] = rest[-4096:]
                    for line in lines:
                        if echo.search(line):
                            sys.stdout.write(line.decode("utf-8", "replace")[:240] + "\n")
                    sys.stdout.flush()
                if SESSION_READY_MARKER in recent + chunk:
                    session_seen = True
                if session_seen:
                    session_ticks += chunk.count(CONTROL_TICK_MARKER)
                recent.extend(chunk)
                del recent[:-8192]
                # Two control ticks after the lab ran means the payload is over.
                if (args.reboot_after_session and session_ticks >= 2
                        and time.monotonic() - reboot_sent_at > 5):
                    write_all(fd, b"reboot\n")
                    reboot_sent_at = time.monotonic()
                    note("reboot_requested reason=session-ended")
            except (OSError, termios.error) as error:
                number = getattr(error, "errno", 0) or 0
                if number in (errno.EAGAIN, errno.EWOULDBLOCK):
                    continue
                note(f"acm_close device={device} errno={number}")
                try:
                    os.close(fd)
                except OSError:
                    pass
                fd = -1
                time.sleep(0.25)
        if fd >= 0:
            os.close(fd)
        for pending in frames.values():
            pending[:] = b"\x00" * len(pending)
        note(f"bridge_complete wifi_config_accepted={'yes' if accepted else 'no'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
