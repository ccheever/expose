# 20260504T164904Z P-MUSTANG Build-Machine Wake-Up Command Surface

Lane: `P-MUSTANG`
Device: Pixel 10 Pro XL Porcelain / `mustang`
Serial: `58160DLCQ001ZL`
Classification: no-device handoff surface

## Purpose

Expose the Mac-side build-machine wake-up packet wrapper through the normal
P-MUSTANG status, blocker, packet, watcher, and wrapper summaries. The earlier
wrapper was useful, but it was only documented; this makes the command visible
in the same artifacts an operator or watcher will already read.

## Change

New field:

```text
mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh
```

Updated:

- `scripts/check-p-mustang-lane-status.sh`
- `scripts/summarize-p-mustang-018-blocker.sh`
- `scripts/prepare-p-mustang-018-wakeup-packet.sh`
- `scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh`
- `scripts/watch-p-mustang-lane-status.sh`
- `scripts/watch-p-mustang-build-machine-status.sh`
- related no-device fixture tests

No phone command, `adb`, `fastboot`, cable-dependent probe, reboot, flash,
board edit, lock creation, or `say` alert was run.

## Verification

Local fixture and syntax checks:

```sh
bash -n scripts/check-p-mustang-lane-status.sh scripts/summarize-p-mustang-018-blocker.sh scripts/prepare-p-mustang-018-wakeup-packet.sh scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh scripts/watch-p-mustang-lane-status.sh scripts/watch-p-mustang-build-machine-status.sh scripts/test-p-mustang-018-attended-preflight.sh scripts/test-p-mustang-018-blocker-summary.sh scripts/test-p-mustang-018-wakeup-packet.sh scripts/test-p-mustang-018-build-machine-wakeup-packet.sh scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-attended-preflight.sh
./scripts/test-p-mustang-018-blocker-summary.sh
./scripts/test-p-mustang-018-wakeup-packet.sh
./scripts/test-p-mustang-watcher-source-ref-env.sh
./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh
```

Results:

```text
PASS ready status=READY_FOR_018_ATTENDED_EXECUTE gaps=0
PASS operator_unavailable status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING gaps=1
PASS missing_lock status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS source_ref_mismatch status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=1
PASS expired_claim status=BLOCKED_018_CLAIMS_OR_LOCKS gaps=6
PASS local_wrapper_previous source=local_attended_remote_wrapper
PASS p-mustang-018-blocker-summary
PASS p-mustang-018-wakeup-packet
PASS p-mustang-watcher-source-ref-env
PASS p-mustang-018-build-machine-wakeup-packet
```

Local no-device smoke checks showed the new field in status, wake-up packet, and
watcher progress/final/stdout surfaces.

Post-push build-machine verification:

```sh
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && git fetch --quiet origin main && git merge --ff-only origin/main'
ssh build-machine 'cd /home/ccheever/projects/expose-p-mustang-main && ./scripts/test-p-mustang-018-attended-preflight.sh && ./scripts/test-p-mustang-018-blocker-summary.sh && ./scripts/test-p-mustang-018-wakeup-packet.sh && ./scripts/test-p-mustang-watcher-source-ref-env.sh && ./scripts/test-p-mustang-018-build-machine-wakeup-packet.sh'
```

Result:

```text
6ec7192b99cbe7ab5d0e776118e0c2bcb4e78035
PASS p-mustang-018-build-machine-wakeup-packet
```

Post-sync authoritative mirrored packet:

```sh
./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote --minutes 45
```

Result: expected `rc=3`.

Key fields:

```text
wrapper_result=REMOTE_PACKET_BLOCKED
remote_packet_result=BLOCKED_OPERATOR_OR_CLAIMS
remote_lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
remote_mustang_018_source_ref=6ec7192b99cbe7ab5d0e776118e0c2bcb4e78035
remote_mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
remote_mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_gap_count=25
local_run_dir=/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20260504T164904Z
```

Build-machine no-device watcher smoke:

```sh
./scripts/watch-p-mustang-lane-status.sh \
  --status-root /tmp/p-mustang-watch-build-wrapper-field.Bf7c2L \
  --interval-seconds 1 \
  --max-iterations 1
```

Result: expected `rc=3`.

Key fields:

```text
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
final_result=TIMEOUT_BASELINE_STATUS
```

## Outcome

Ready, still blocked. The command to produce a build-machine-backed Porcelain
handoff is now visible from the normal no-device status surfaces. It does not
authorize a phone run; 018 still needs the operator plus live P-MUSTANG board
rows and lock owner files.
