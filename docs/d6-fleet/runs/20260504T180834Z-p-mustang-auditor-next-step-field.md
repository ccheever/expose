# 20260504T180834Z P-MUSTANG Auditor Next-Step Field

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device D6 audit clarity

## Purpose

Make the D6 completion auditor itself emit the machine-readable gap summary
that status, blocker summaries, and wake-up packets were already deriving from
raw `GAP` lines. This avoids relying on wrapper-specific parsing when deciding
what the current Porcelain D6 blocker actually is.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Updated:

- `scripts/audit-p-mustang-d6-completion.sh`
- `scripts/check-p-mustang-max77759-intake.sh`
- `scripts/check-p-mustang-lane-status.sh`
- `scripts/summarize-p-mustang-018-blocker.sh`
- related no-device fixtures

The auditor now emits:

```text
d6_audit_gap_keys=<comma-separated GAP keys>
d6_audit_minimum_next_step=<classified next step>
```

Status and blocker summaries now carry `d6_audit_minimum_next_step` directly,
while preserving the existing `d6_audit_effective_*` fields.

## Verification

Local no-device fixtures:

```sh
bash -n scripts/audit-p-mustang-d6-completion.sh scripts/check-p-mustang-max77759-intake.sh scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-status-d6-manifest.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
for t in scripts/test-p-mustang-*.sh; do "$t"; done
```

Build-machine after fast-forward to `cf73d34`:

```sh
bash -n scripts/audit-p-mustang-d6-completion.sh scripts/check-p-mustang-max77759-intake.sh scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-status-d6-manifest.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-018-attended-preflight.sh
```

Real build-machine D6 audit against retained Porcelain 017 evidence and the
pinned P-MUSTANG rootfs bundle:

```text
audit_rc=3
usb_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
usb_candidate_downstream=no
usb_candidate_hid=no
usb_candidate_input=no
pass_count=6
gap_count=25
d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
audit_result=FAIL_D6_INCOMPLETE
audit_out=/tmp/p-mustang-d6-audit-cf73d34.OaD493/audit.txt
```

Real build-machine no-device status:

```text
status_rc=3
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
d6_audit_effective_authority=p_mustang_intake
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
status_file=/tmp/p-mustang-status-cf73d34.zuzwgf/status.txt
```

## Outcome

Ready, still blocked. The actual Porcelain D6 audit still fails with 25 gaps.
The auditor now names the next minimum step directly: run the attended 018
module/bind audit before any Pixel rootfs persistence work.
