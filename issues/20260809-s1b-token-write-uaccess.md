# S1b MARK token write denied on the SSH/uaccess host

**Opened:** 2026-08-09
**Systems:** Operations, Stage0, Device Support
**Related:** LLP 0162 §7.2 (token protocol) / §12, LLP 0126 (build machine)
**Severity:** blocked the rung-7a MARK checkpoint; fixed host-side + preflight

## What happened

The attended MARK run reached the token handshake and aborted there,
fail-closed (no write, phone auto-recovered). The runner delivers the run-unique
token by writing `TOKEN <value>` to the stage0 `/dev/ttyACM*` console; the write
got `Permission denied` repeatedly.

## Mechanism (the read-vs-write puzzle)

- The ACM **capture** reads the console with a plain `cat` (read-only open) and
  succeeds — a read path exists for the SSH user. No special tool, flag, or
  elevation; it is just an ordinary read open.
- The token **write** opens the same node write-only and fails `EACCES`.
- Host is **Ubuntu 25.10**, which uses systemd-logind **`uaccess`**: a POSIX ACL
  grants removable-device access to the **physically-logged-in seat** user, not
  to SSH sessions. The runner runs over SSH (seatless), so it gets no seat ACL.
- **dialout does not help** — verified live: the owner added `ccheever` to
  dialout, retried, and the write still failed. The write path is gated by the
  seat ACL, and the previously-installed rule's own `TAG+="uaccess"` is what
  imposes seat-only access; the dialout group bit is not the operative control.

## Fix

1. **`scripts/60-expose-stage0-usb.rules`** (repo-tracked): for the Expose
   stage0 console gadget only (1d6b:0104, serial `expose-stage0-clear`), set
   `MODE="0666"` with **no `uaccess` tag**, and mark it `ID_MM_*_IGNORE` so
   ModemManager leaves it alone. World-rw is seat-independent → the SSH runner
   can write. Install once:
   ```
   sudo cp scripts/60-expose-stage0-usb.rules /etc/udev/rules.d/
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```
2. **Runner preflight** `require_token_write_channel` (in
   `scripts/run-n-silver-s1b-7a-attended.sh`, `--execute` path): verifies the
   rule is installed and current (0666, no uaccess on the ttyACM line) **before
   booting**, failing early with the exact remedy so no session is stranded.
3. **Runtime probe**: the moment the console appears, `test -w` on it aborts
   within seconds if the rule did not apply to that instance (belt-and-braces
   for a not-yet-triggered rule), instead of burning the 90 s handshake window.

The mark image (`5d727700…`) is unchanged and still validated; this is entirely
host-config + runner-preflight.

## Why not other options

- **Route the token through the capture's channel:** the capture only ever
  *reads*; there is no writable handle to reuse. A combined rw open would need
  write perm too.
- **Image-side device-generated token (no host write):** cleanest long-term,
  but changes the validated mark image and needs a fresh dry pass; deferred so
  this session's validated image is preserved. Noted as a future simplification.

## Status

Fixed host-side + preflight; rule staged next to the runner on the bench.
Owner installs the rule once (checklist). Move to `issues/closed/` after the
next attended MARK run confirms the token lands.
