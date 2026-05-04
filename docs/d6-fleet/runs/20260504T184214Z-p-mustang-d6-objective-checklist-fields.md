# 20260504T184214Z P-MUSTANG D6 Objective Checklist Fields

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device completion-audit status surface

## Purpose

Make the Porcelain D6 auditor and status path emit the explicit objective,
required deliverables, required evidence paths, missing requirements, and
completion status. The existing audit already failed D6 correctly; this change
makes the prompt-to-artifact checklist machine-readable for the final completion
decision.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Committed and pushed:

```text
5b5de4774a00f55fa4448ceb5e1bc496c1cd622d p-mustang: emit d6 objective checklist fields
30984a999d21fe283072bf322672c96daa4aeafb p-mustang: expose effective d6 checklist status
```

The auditor now emits:

```text
d6_objective=porcelain_single_device_d6
d6_required_deliverables=<csv>
d6_required_evidence_paths=<csv>
d6_completion_missing_requirements=<csv or none>
d6_completion_audit_status=<PASS|FAIL>
```

The intake, lane status, wake-up packet, wrapper freshness, and effective
status surfaces carry those fields. On the Mac, direct `d6_objective` can be
`missing` because direct audit artifacts live on build-machine; the effective
fields now point at the fresh build-machine wrapper.

## Verification

Local no-device checks:

```sh
bash -n scripts/audit-p-mustang-d6-completion.sh scripts/check-p-mustang-max77759-intake.sh scripts/check-p-mustang-lane-status.sh scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-status-d6-manifest.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-status-d6-manifest.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-attended-preflight.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t"; done
git diff --check
```

Build-machine checks:

```text
PASS p-mustang-018-attended-preflight
```

Earlier in the same change set, the full P-MUSTANG no-device suite passed on
build-machine at `5b5de47`; the follow-up effective-status patch touched only
`scripts/check-p-mustang-lane-status.sh` and its attended-preflight fixture.

Refreshed build-machine wake-up wrapper:

```text
wrapper_source_ref=30984a999d21fe283072bf322672c96daa4aeafb
local_packet_freshness_result=CURRENT
remote_d6_objective=porcelain_single_device_d6
remote_d6_completion_audit_status=FAIL
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
remote_candidate_scan_result=NO_READY_CANDIDATES
```

Local status after wrapper refresh:

```text
mustang_018_build_machine_wakeup_freshness_result=CURRENT
d6_effective_objective=porcelain_single_device_d6
d6_effective_completion_audit_status=FAIL
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_gap_count=25
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
```

## Outcome

Ready, still blocked. The final completion-audit surface is now explicit:
Porcelain's D6 objective is known, the required deliverables are known, and the
current authoritative audit status is `FAIL`.
