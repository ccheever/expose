# 20260504T175707Z P-MUSTANG Direct D6 Next Step

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device status clarity

## Purpose

Make the authoritative build-machine P-MUSTANG status name the same minimum D6
next step that the mirrored wake-up packet already names. Before this change,
direct status could report `d6_audit_effective_result=FAIL_D6_INCOMPLETE` and
`d6_audit_effective_gap_count=25` while leaving
`d6_audit_effective_minimum_next_step=missing` unless a wrapper packet supplied
the grouped D6 gap summary.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Updated `scripts/check-p-mustang-lane-status.sh` to classify
`d6_audit_effective_gap_keys` directly when no fresh wrapper next-step field is
available. The classification matches the wake-up packet grouping:

- built-in display, Expose kernel/PID1/no-stock-init, or keyboard gaps:
  `attended_018_module_bind_audit_before_rootfs_persistence`
- rootfs readback or reboot/power-cycle persistence gaps:
  `rootfs_readback_and_persistence_after_keyboard_positive`
- recovery, non-operator reproduction, or evidence-control gaps:
  `recovery_reproduction_and_evidence_control_after_d6_run`

Updated `scripts/test-p-mustang-018-attended-preflight.sh` with a direct
no-wrapper fixture that proves status can derive the next step from manifest D6
gap keys alone.

## Verification

Local no-device fixture set:

```sh
bash -n scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
for t in scripts/test-p-mustang-*.sh; do "$t"; done
```

Results:

```text
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
PASS direct_d6_next_step next=attended_018_module_bind_audit_before_rootfs_persistence
PASS local_wrapper_previous source=local_attended_remote_wrapper
PASS p-mustang-status-d6-manifest
PASS p-mustang-018-blocker-summary
PASS p-mustang-watcher-source-ref-env
PASS p-mustang-018-wakeup-packet-current
PASS all scripts/test-p-mustang-*.sh
```

## Outcome

Ready, still blocked. Porcelain remains D6-incomplete; the useful unattended
answer is stable without relying on the wrapper packet: the next minimum step is
the attended 018 module/bind audit, before any rootfs persistence work.
