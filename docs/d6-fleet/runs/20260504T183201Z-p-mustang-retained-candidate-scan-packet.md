# 20260504T183201Z P-MUSTANG Retained Candidate Scan Packet

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device packet/status evidence scan

## Purpose

Make the Porcelain 018 wake-up packet report whether retained Pixel evidence
already contains a candidate that should supersede the attended 018 module/bind
audit. This keeps the lane from waking up stale: a fresh packet now says both
what D6 is missing and whether previous evidence has reopened a better branch.

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Change

Committed and pushed:

```text
e5a0486029393bc31be7e2107743b4549bcece05 p-mustang: surface retained candidate scan in packets
```

Updated:

- `scripts/prepare-p-mustang-018-wakeup-packet.sh`
- `scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/check-p-mustang-018-wakeup-packet-current.sh`
- `scripts/check-p-mustang-lane-status.sh`
- related P-MUSTANG no-device fixtures

The wake-up packet now runs `scripts/scan-p-mustang-replication-candidates.sh`
as a non-fatal retained-evidence check and carries these fields through the
build-machine wrapper, freshness checker, and lane status:

```text
candidate_scan_result
candidate_scan_scanned
candidate_scan_ready
candidate_scan_malformed
remote_candidate_scan_result
mustang_018_build_machine_wakeup_remote_candidate_scan_result
```

## Verification

Local no-device checks:

```sh
bash -n scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/check-p-mustang-018-wakeup-packet-current.sh scripts/check-p-mustang-lane-status.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-018-wakeup-packet-current.sh scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-018-wakeup-packet-current.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
./scripts/test-p-mustang-018-attended-preflight.sh
for t in $(rg --files scripts | rg '^scripts/test-p-mustang-.*\.sh$' | sort); do "$t"; done
git diff --check
```

Build-machine after fast-forward to `e5a0486`:

```text
PASS p-mustang-018-build-machine-wakeup-packet
PASS p-mustang-018-wakeup-packet-current
PASS p-mustang-018-wakeup-packet
PASS p-mustang-status-d6-manifest
PASS p-mustang-watcher-source-ref-env
```

Full P-MUSTANG no-device fixture set passed on both the Mac and build-machine.

Refreshed build-machine wake-up wrapper:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
wrapper_source_ref=e5a0486029393bc31be7e2107743b4549bcece05
remote_packet_result=BLOCKED_OPERATOR_OR_CLAIMS
remote_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
remote_d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
remote_candidate_scan_result=NO_READY_CANDIDATES
remote_candidate_scan_scanned=2
remote_candidate_scan_ready=0
remote_candidate_scan_malformed=0
local_packet_freshness_result=CURRENT
local_packet_freshness_gap_count=0
local_packet_freshness_gaps=none
```

Local status after wrapper refresh:

```text
mustang_018_build_machine_wakeup_freshness_result=CURRENT
mustang_018_build_machine_wakeup_remote_d6_audit_result=FAIL_D6_INCOMPLETE
mustang_018_build_machine_wakeup_remote_d6_audit_gap_count=25
mustang_018_build_machine_wakeup_remote_candidate_scan_result=NO_READY_CANDIDATES
mustang_018_build_machine_wakeup_remote_candidate_scan_scanned=2
mustang_018_build_machine_wakeup_remote_candidate_scan_ready=0
mustang_018_build_machine_wakeup_remote_candidate_scan_malformed=0
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
```

## Outcome

Ready, still blocked. The current retained Pixel evidence does not reopen
Porcelain: two bundles were scanned, zero were ready for board review, and the
minimum next step remains the attended 018 module/bind audit.
