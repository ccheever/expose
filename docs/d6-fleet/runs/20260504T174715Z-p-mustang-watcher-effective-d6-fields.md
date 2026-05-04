# 20260504T174715Z P-MUSTANG Watcher Effective D6 Fields

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device watcher status surface

## Purpose

Carry the effective D6 audit fields through the P-MUSTANG watcher outputs, not
only through raw status and blocker summaries. This keeps local progress files,
final watcher summaries, and status-change command environments aligned with
the new `d6_audit_effective_*` blocker surface.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Updated:

- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`
- `scripts/test-p-mustang-watcher-source-ref-env.sh`

Watcher progress/final/env output now carries:

```text
d6_audit_effective_authority
d6_audit_effective_result
d6_audit_effective_gap_count
d6_audit_effective_gap_keys
d6_audit_effective_log
d6_audit_effective_minimum_next_step
```

## Verification

Local no-device fixture set:

```sh
bash -n scripts/check-p-mustang-lane-status.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/summarize-p-mustang-018-blocker.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
```

Results:

```text
PASS p-mustang-018-wakeup-packet-current
PASS p-mustang-018-blocker-summary
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
PASS local_wrapper_previous source=local_attended_remote_wrapper
PASS p-mustang-watcher-source-ref-env
```

Real one-iteration local watcher:

```sh
./scripts/watch-p-mustang-lane-status.sh --status-root /tmp/p-mustang-watcher-effective.xzjOGi --interval-seconds 1 --max-iterations 1
```

Result: expected `rc=3`, `final_result=TIMEOUT_BASELINE_STATUS`.

Key fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
d6_audit_effective_authority=build_machine_wakeup_wrapper
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
```

Real one-iteration build-machine watcher:

```sh
./scripts/watch-p-mustang-build-machine-status.sh --status-root /tmp/p-mustang-build-watcher-effective.S2QPPQ --remote-status-root /tmp/p-mustang-build-watcher-effective-remote --interval-seconds 1 --max-iterations 1
```

Result: expected `rc=3`, `final_result=TIMEOUT_BASELINE_STATUS`.

Key fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
d6_audit_effective_authority=p_mustang_intake
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
```

## Outcome

Ready, still blocked. Watchers now preserve the same effective D6 blocker
answer as status and blocker summaries: Porcelain remains D6-incomplete, with
the next meaningful phone work still gated on an attended 018 run.
