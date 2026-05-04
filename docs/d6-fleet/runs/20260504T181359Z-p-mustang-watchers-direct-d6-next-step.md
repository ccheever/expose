# 20260504T181359Z P-MUSTANG Watchers Direct D6 Next Step

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device watcher status surface

## Purpose

Carry the auditor's direct `d6_audit_minimum_next_step` field through watcher
progress, final summaries, stdout, and status-change environments. The previous
watcher surface carried `d6_audit_effective_minimum_next_step`, but the raw
auditor field could be lost after `scripts/audit-p-mustang-d6-completion.sh`
started emitting it directly.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Updated:

- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`
- `scripts/test-p-mustang-watcher-source-ref-env.sh`

Watcher outputs now include:

```text
d6_audit_minimum_next_step
final_d6_audit_minimum_next_step
P_MUSTANG_D6_AUDIT_MINIMUM_NEXT_STEP
```

The existing effective field remains unchanged and is still the operator-facing
answer when local Mac status relies on a fresh build-machine wake-up mirror.

## Verification

Local no-device fixtures:

```sh
bash -n scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
for t in scripts/test-p-mustang-*.sh; do "$t"; done
```

Real local one-iteration watcher:

```text
watch_rc=3
final_result=TIMEOUT_BASELINE_STATUS
final_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
final_d6_audit_minimum_next_step=missing
final_d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
watch_dir=/tmp/p-mustang-watcher-d6-next-field.RwW3oI
```

The direct local field is expectedly `missing` on the Mac because the direct D6
audit artifacts live on build-machine. The effective field remains populated
from the fresh mirrored wrapper.

## Outcome

Ready, still blocked. Watcher surfaces now preserve both the direct auditor next
step where available and the effective next step used for operator handoff.
