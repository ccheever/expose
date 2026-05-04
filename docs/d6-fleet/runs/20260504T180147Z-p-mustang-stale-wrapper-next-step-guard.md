# 20260504T180147Z P-MUSTANG Stale Wrapper Next-Step Guard

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device status freshness guard

## Purpose

Prevent stale mirrored wake-up packet metadata from supplying
`d6_audit_effective_minimum_next_step`. The status checker now trusts the
wrapper's remote D6 next-step field only when
`mustang_018_build_machine_wakeup_freshness_result=CURRENT`; otherwise it
derives the next step from the effective D6 gap keys.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Updated `scripts/check-p-mustang-lane-status.sh` so
`mustang_018_build_machine_wakeup_remote_d6_gap_minimum_next_step` is used only
from a current wrapper. If the wrapper is missing or stale, direct
`p_mustang_intake` gap keys determine the next step.

Updated `scripts/test-p-mustang-018-attended-preflight.sh` with a stale-wrapper
fixture whose remote next step is deliberately wrong. The fixture confirms the
effective next step still resolves to:

```text
attended_018_module_bind_audit_before_rootfs_persistence
```

## Verification

Local no-device fixture set:

```sh
bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-attended-preflight.sh
for t in scripts/test-p-mustang-*.sh; do "$t"; done
```

Results:

```text
PASS direct_d6_next_step next=attended_018_module_bind_audit_before_rootfs_persistence
PASS stale_wakeup_wrapper_next_step next=attended_018_module_bind_audit_before_rootfs_persistence
PASS all scripts/test-p-mustang-*.sh
```

## Outcome

Ready, still blocked. A stale wake-up packet can no longer hide the direct
build-machine D6 answer; Porcelain remains gated on the attended 018 module/bind
audit before rootfs persistence work.
