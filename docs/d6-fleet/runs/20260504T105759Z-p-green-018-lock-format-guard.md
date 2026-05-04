# P-GREEN 018 Lock Format Guard

Time: 2026-05-04T10:57:59Z
Lane: P-GREEN
Attention: host-only script hardening
Classification: no phone command, no `adb`, no `fastboot`

## Change

`scripts/run-p-green-module-bind-audit-018.sh` now accepts the lock layouts
seen across today's fleet work instead of only `$resource.lock/owner` and
`$resource/owner`:

```text
$LOCK_ROOT/$resource.lock/owner
$LOCK_ROOT/$resource.lock/claim.txt
$LOCK_ROOT/$resource/owner
$LOCK_ROOT/$resource/claim.txt
$LOCK_ROOT/$resource.lock
$LOCK_ROOT/$resource
```

The lane parser also accepts both `lane=P-GREEN` and `Lane: P-GREEN`, while
keeping the existing pipe-delimited fallback.

## Verification

Host-only syntax and dry-run fixture:

```text
bash -n scripts/run-p-green-module-bind-audit-018.sh
lock_build-machine-adb-server_lane=P-GREEN
lock_build-machine-fastboot_lane=P-GREEN
lock_build-machine-usb-p-green_lane=P-GREEN
lock_pixel-destructive-write_lane=P-GREEN
qualification_result=PASS_QUALIFICATION_SMOKE
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

The fixture used fake local artifact hashes and did not contact any phone. This
only prevents a future P-GREEN 018 run from being blocked by a harmless lock
file shape mismatch after the board and physical resources are actually
available.
