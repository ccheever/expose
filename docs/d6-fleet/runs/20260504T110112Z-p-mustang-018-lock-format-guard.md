# 20260504T110112Z P-MUSTANG 018 Lock Format Guard

Lane: `P-MUSTANG`
Attention: host-only script hardening
Classification: no phone command, no `adb`, no `fastboot`, no `say`

## Change

`scripts/run-p-mustang-module-bind-audit-018.sh` now accepts the live fleet
lock layouts seen by the P-GREEN lane:

```text
$LOCK_ROOT/$resource.lock/owner
$LOCK_ROOT/$resource.lock/claim.txt
$LOCK_ROOT/$resource/owner
$LOCK_ROOT/$resource/claim.txt
$LOCK_ROOT/$resource.lock
$LOCK_ROOT/$resource
```

The lane parser also accepts `lane=P-MUSTANG`, `Lane: P-MUSTANG`, and the
existing pipe-delimited owner format.

## Why This Matters

The Porcelain 018 runner was already board-gated and lock-gated, but it could
still have rejected a valid future fleet claim if another agent created
`claim.txt` or direct resource-file locks instead of `owner` files. This
change does not loosen resource ownership: execution still requires every
required lock to parse as `P-MUSTANG`.

## Verification

Host-only checks:

```text
bash -n scripts/run-p-mustang-module-bind-audit-018.sh
lock_build-machine-adb-server_lane=P-MUSTANG
lock_build-machine-fastboot_lane=P-MUSTANG
lock_build-machine-usb-p-mustang_lane=P-MUSTANG
lock_pixel-destructive-write_lane=P-MUSTANG
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

The first dry-run fixture used temporary local lock files in all newly accepted
shapes. A second build-machine dry-run used the real artifact/oracle tree plus
temporary lock files and wrote:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T110213Z/summary.txt
```

That build-machine summary recorded all four required Pixel locks as
`P-MUSTANG`, `gate_gap_count=0`, and
`DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`. No phone transport was contacted.
