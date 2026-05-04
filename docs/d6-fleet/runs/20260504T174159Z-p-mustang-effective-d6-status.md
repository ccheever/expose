# 20260504T174159Z P-MUSTANG Effective D6 Status Surface

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device status/blocker clarity

## Purpose

Make the Mac-side P-MUSTANG status answer why Porcelain is blocked even when
the local Mac does not have the build-machine D6 audit artifacts. The
authoritative build-machine wake-up wrapper already mirrors the remote D6 audit
verdict; the local status now promotes that fresh mirrored verdict into
`d6_audit_effective_*` fields instead of leaving the operator-facing status at
only `d6_audit_result=missing`.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Updated:

- `scripts/check-p-mustang-018-wakeup-packet-current.sh`
- `scripts/check-p-mustang-lane-status.sh`
- `scripts/summarize-p-mustang-018-blocker.sh`
- related no-device fixture tests

New status/blocker fields include:

```text
mustang_018_build_machine_wakeup_remote_d6_audit_result=<remote result>
mustang_018_build_machine_wakeup_remote_d6_audit_gap_count=<remote count>
mustang_018_build_machine_wakeup_remote_d6_audit_gap_keys=<remote keys>
mustang_018_build_machine_wakeup_remote_d6_gap_minimum_next_step=<remote next step>
d6_audit_effective_authority=<p_mustang_intake|build_machine_wakeup_wrapper|missing>
d6_audit_effective_result=<result>
d6_audit_effective_gap_count=<count>
d6_audit_effective_gap_keys=<keys>
d6_audit_effective_minimum_next_step=<next step>
```

## Verification

Local no-device fixtures:

```sh
bash -n scripts/check-p-mustang-lane-status.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/summarize-p-mustang-018-blocker.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-attended-preflight.sh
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
```

Real local no-device status against the current mirrored packet:

```sh
./scripts/check-p-mustang-lane-status.sh --status-file /tmp/p-mustang-effective-d6-status2.4ukxbm/status.txt
./scripts/summarize-p-mustang-018-blocker.sh /tmp/p-mustang-effective-d6-status2.4ukxbm/status.txt
```

Result: expected `rc=3`.

Key fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_build_machine_wakeup_freshness_result=CURRENT
mustang_018_build_machine_wakeup_remote_d6_audit_result=FAIL_D6_INCOMPLETE
mustang_018_build_machine_wakeup_remote_d6_audit_gap_count=25
d6_audit_result=missing
d6_audit_effective_authority=build_machine_wakeup_wrapper
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
operator_blocker=yes
board_claim_blockers=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
lock_blockers=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
```

## Outcome

Ready, still blocked. The useful no-device answer for Porcelain is now explicit:
the fresh build-machine wrapper is authoritative for the D6 audit on the Mac,
D6 remains incomplete with 25 gaps, and the minimum next step is the attended
018 module/bind audit before any Pixel rootfs persistence work.
