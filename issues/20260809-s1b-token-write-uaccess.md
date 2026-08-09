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

## STILL FAILING after the rule — instrumentation added (2026-08-09)

The 0666 rule is installed and verified, and a live dry-boot diagnostic
sampled `/dev/ttyACM0` = `crw-rw-rw- root plugdev`, `getfacl other::rw-`, no
uaccess, `test -w` = WRITABLE. Yet four `--execute` MARK attempts still fail the
token write with `EACCES` for the full handshake window, and the earlier
`test -w` gate passed while the raw `printf` open failed. So the device is
writable when settled/passively sampled, but the write open is denied during
the active MARK run. `test -w` (access(2)) disagreeing with `open(O_WRONLY)` is
the crux.

**Instrumentation (runner-only, mark image unchanged).** The token path now, per
iteration, dumps to `04-write/token-channel-probe.log`, timestamped: `id`
(once), `ls -l /dev/ttyACM*` (ALL nodes), `stat` mode/owner of the target,
`getfacl` ACL, `test -w`, open **holders** via `fuser`/`lsof`, and the REAL
`open(O_WRONLY)` errno (no longer swallowed). The write is the probe and is
attempted against the capture's node **and every other ttyACM node**, recording
which node accepts it (`04-write/token-write-node.txt`) — self-healing a
node-mismatch in practice while logging the mechanism. It never counts the token
delivered until a real write opens, and aborts with the full dump if none does.

**Candidate mechanisms and how the dump decides each:**

- **Node/staleness (H3).** `start_acm_capture` runs *before* `fastboot boot`, so
  it can latch a stale/other `ttyACM` while the real stage0 console enumerates
  as a different node; the write then targets the wrong node. Decide: the dump
  lists all nodes and `token-write-node.txt` names the node that accepted the
  write — if it differs from the capture's `acm-device.txt`, this was it (now
  self-healed by the all-node probe).
- **Timing (H1).** The node is (re)created at default `0660` and the write races
  ahead of udev's `0666`. Decide: per-iteration `stat` shows `0660` throughout
  (stuck) vs oscillating vs settled `0666`.
- **Concurrency / ModemManager.** ModemManager is **active** on the host; even
  with `ID_MM_*_IGNORE` it may open the port. Decide: `holders` shows
  `ModemManager` (or the capture's `cat`) holding the node during the failed
  write. (An exclusive holder usually yields `EBUSY`, not `EACCES`, so this is a
  weaker fit but now observable.)
- **MAC denial (H4).** **AppArmor is active** on the host. A MAC policy can deny
  `open(O_WRONLY)` on a tty while `access(2)` passes — exactly the `test -w`
  vs open split seen. Decide: after a failed run, `sudo dmesg | grep -i
  "apparmor.*DENIED.*ttyACM"` (needs sudo; note for the operator). If the node
  is `0666`, no holder, `test_w=yes`, and open still `EACCES`, MAC is the prime
  suspect and the fix is an AppArmor allowance, not perms.

**Best-supported call (tentative, pending the dump):** the write failing for the
*entire* window (not intermittently) argues against pure oscillation (H1) and
points at either a wrong/stale node (H3 — the all-node probe should now just
make it work) or an open-level denial that access(2) doesn't see (MAC/MM). The
next attended attempt is now decidable evidence rather than another blind
EACCES.

**Definitive fallback if host-perms prove intractable:** have the *device*
generate the run token (device→host read, which works) instead of the host
writing it — eliminates the write entirely. That is an image change (needs a
fresh dry pass) so it is held unless the instrumented run shows the host-side
path can't be made reliable.

## Status

Instrumented; runner deployed to the bench. Next attended MARK attempt produces
a decidable `token-channel-probe.log`. Report the log; the fix follows the
mechanism it reveals.
