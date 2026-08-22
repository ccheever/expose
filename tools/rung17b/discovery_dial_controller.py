#!/usr/bin/env python3
"""Minimal host controller for the N-CLEAR rung-17b *discovery* dial.

Reads the Stage0 ACM console line by line, tees every line to the evidence
log, and answers exactly one device challenge: when the native QMI client
emits `EXPOSE_RUNG17B_DIAL_READY_V1 dial=<64hex>` it writes the nonce-bound
`EXPOSE_RUNG17B_DIAL_GO_V1 dial=<64hex>` command back, but only if the
operator armed this run (`--armed`) after the consenting peer was reviewed.
No other peer-wire command is ever sent: the audio-confirmation, callback,
hangup, and attestation challenges of the credited flow are not answered
because this discovery image compiles them out.

@ref LLP 0157#17b-phone-call — the human permit is a fresh, run-bound
action immediately before the sole Voice Dial; this controller is the
discovery-grade stand-in for tools/rung17b/peer_controller.py.
"""
import argparse
import os
import re
import select
import sys
import time

READY = re.compile(rb"^EXPOSE_RUNG17B_DIAL_READY_V1 dial=([0-9a-f]{64})\r?\n$")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", required=True)
    parser.add_argument("--log", required=True)
    parser.add_argument("--timeout-seconds", type=int, default=600)
    parser.add_argument("--armed", action="store_true",
                        help="answer the dial challenge with DIAL_GO")
    args = parser.parse_args()

    fd = os.open(args.device, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        import termios
        attrs = termios.tcgetattr(fd)
        attrs[0] = 0  # iflag
        attrs[1] = 0  # oflag
        attrs[2] = (attrs[2] & ~termios.PARENB & ~termios.CSIZE) | termios.CS8 | termios.CLOCAL | termios.CREAD
        attrs[3] = 0  # lflag: raw, no echo
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
    except Exception as exc:  # noqa: BLE001
        print(f"controller termios_setup=skipped reason={exc}", flush=True)

    deadline = time.monotonic() + args.timeout_seconds
    buf = b""
    go_sent = 0
    with open(args.log, "ab", buffering=0) as log:
        log.write(f"controller event=open device={args.device} armed={int(args.armed)}\n".encode())
        while time.monotonic() < deadline:
            ready, _, _ = select.select([fd], [], [], 1.0)
            if not ready:
                continue
            try:
                chunk = os.read(fd, 4096)
            except BlockingIOError:
                continue
            except OSError as exc:
                log.write(f"controller event=read_error errno={exc.errno}\n".encode())
                break
            if not chunk:
                log.write(b"controller event=eof\n")
                break
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                line += b"\n"
                log.write(line)
                match = READY.match(line)
                if match:
                    nonce = match.group(1)
                    if args.armed and go_sent == 0:
                        cmd = b"EXPOSE_RUNG17B_DIAL_GO_V1 dial=" + nonce + b"\n"
                        os.write(fd, cmd)
                        go_sent += 1
                        log.write(b"controller event=dial_go_sent nonce=" + nonce[:12] + b"\n")
                        print(f"controller dial_go_sent nonce={nonce[:12].decode()}", flush=True)
                    else:
                        log.write(b"controller event=dial_ready_not_armed\n")
                        print("controller dial_ready_not_armed", flush=True)
                text = line.decode("ascii", "replace").rstrip()
                if text.startswith(("voice_", "imsa_ready", "ims_dcm phase=pdp", "qmi_call_done", "rung17b_general_data")):
                    print(text[:160], flush=True)
        log.write(f"controller event=close go_sent={go_sent}\n".encode())
    os.close(fd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
