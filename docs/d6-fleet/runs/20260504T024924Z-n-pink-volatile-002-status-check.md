# 20260504T024924Z N-PINK Volatile 002 Status Check

Lane: `N-PINK`
Attention: unattended
Status: ready-attended / D6 incomplete

## Purpose

Validate the updated N-PINK lane-status checker after staging
`bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002` to the Windows
bench. This was a read-only status check only: no `adb`, no `fastboot`, no
flash, no reboot, and no phone probe.

## Command

```bash
scripts/check-n-pink-lane-status.sh --check-windows
```

## Result

```text
timestamp_utc=20260504T024924Z
volatile_sha256_expected=6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f
windows_volatile_path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002\boot.img
local_poller_count=0
windows_volatile_exists=yes
windows_volatile_sha256=6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f
windows_poller_count=0
windows_volatile_drill_count=0
windows_volatile_zip_count=0
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=29
next_attended_label=n-pink-current-keyboard-shell-volatile-002
lane_status=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
```

The first run of the checker immediately after staging briefly reported
`local_poller_count=1`; a direct process scan found no matching process, and
the rerun above returned `local_poller_count=0`. Treat the first report as a
transient false positive from nearby staging/SSH activity, not an active stale
poller.

## Next

Use `docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md`
for the attended run. The expected typed sequence remains:

```text
STATUS
MARK PINKD6
READMARK
DONE
```

This check does not advance D6. N-PINK still lacks physical USB keyboard shell
input, persistent rootfs readback, reboot/power-cycle proof, and non-operator
reproduction.
